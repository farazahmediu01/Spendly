import hashlib
import hmac
import logging
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, Request, Response, BackgroundTasks

load_dotenv()

from database import init_db, insert_expense
from core import process_text_message, transcribe_audio, extract_expense_from_image
from whatsapp_client import WhatsAppClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "spendly-verify-2026")
APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")

wa = WhatsAppClient()
processed_ids: set[str] = set()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    logger.info("Spendly WhatsApp bot started")
    yield
    await wa.close()
    logger.info("Spendly WhatsApp bot stopped")


app = FastAPI(title="Spendly WhatsApp", lifespan=lifespan)


def verify_signature(payload: bytes, signature: str) -> bool:
    if not APP_SECRET:
        return True
    expected = hmac.HMAC(APP_SECRET.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={expected}", signature)


@app.get("/")
async def health():
    return {"status": "ok", "service": "Spendly WhatsApp"}


@app.get("/webhook")
async def verify_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        logger.info("Webhook verified successfully")
        return Response(content=challenge, media_type="text/plain")

    logger.warning(f"Webhook verification failed: mode={mode}, token={token}")
    return Response(status_code=403)


@app.post("/webhook")
async def receive_webhook(request: Request, background_tasks: BackgroundTasks):
    body_bytes = await request.body()

    signature = request.headers.get("X-Hub-Signature-256", "")
    if not verify_signature(body_bytes, signature):
        logger.warning("Invalid webhook signature")
        return Response(status_code=403)

    body = await request.json()

    try:
        entry = body.get("entry", [])
        if not entry:
            return Response(status_code=200)

        changes = entry[0].get("changes", [])
        if not changes:
            return Response(status_code=200)

        value = changes[0].get("value", {})
        messages = value.get("messages", [])
        if not messages:
            return Response(status_code=200)

        for message in messages:
            msg_id = message.get("id", "")
            if msg_id in processed_ids:
                continue
            processed_ids.add(msg_id)

            # Cap processed IDs to prevent memory leak
            if len(processed_ids) > 5000:
                to_remove = list(processed_ids)[:2500]
                for item in to_remove:
                    processed_ids.discard(item)

            background_tasks.add_task(handle_message, message)

    except Exception:
        logger.exception("Error parsing webhook payload")

    return Response(status_code=200)


async def handle_message(message: dict):
    sender = message.get("from", "")
    msg_type = message.get("type", "")
    msg_id = message.get("id", "")

    logger.info(f"Processing {msg_type} message from {sender} (id: {msg_id})")

    await wa.mark_as_read(msg_id)

    try:
        if msg_type == "text":
            text = message["text"]["body"]
            reply, chart = await process_text_message(text, sender, input_type="text")

        elif msg_type == "audio":
            media_id = message["audio"]["id"]
            audio_bytes, mime = await wa.download_media(media_id)
            transcription = await transcribe_audio(audio_bytes, mime)
            reply, chart = await process_text_message(transcription, sender, input_type="voice")
            reply = f"_🎙️ Heard: \"{transcription}\"_\n\n{reply}"

        elif msg_type == "image":
            media_id = message["image"]["id"]
            image_bytes, mime = await wa.download_media(media_id)
            data = await extract_expense_from_image(image_bytes, mime)
            expense_id = await insert_expense(data.model_dump(), user_phone=sender, input_type="image")
            reply = (
                f"✅ *Expense Logged from Invoice!*\n\n"
                f"• *Vendor:* {data.vendor}\n"
                f"• *Amount:* {data.currency} {data.amount:,.0f}\n"
                f"• *Category:* {data.category}\n"
                f"• *Date:* {data.date}\n"
                f"• *Payment:* {data.payment_method}\n"
                f"• *ID:* {expense_id}\n\n"
                f"Send \"undo\" to remove this entry."
            )
            chart = None

        else:
            reply = "I can handle text messages, voice notes, and invoice photos. Try sending one of those!"
            chart = None

        if chart:
            await wa.send_image(sender, chart, caption=reply[:1024])
            if len(reply) > 1024:
                await wa.send_text(sender, reply)
        else:
            await wa.send_text(sender, reply)

        logger.info(f"Reply sent to {sender}")

    except Exception:
        logger.exception(f"Error processing message from {sender}")
        await wa.send_text(sender, "Something went wrong. Please try again. 🔄")
