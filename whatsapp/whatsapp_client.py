import logging
import os

import httpx
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

API_VERSION = "v21.0"


class WhatsAppClient:
    def __init__(self):
        self.phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
        self.access_token = os.getenv("WHATSAPP_ACCESS_TOKEN")
        self.base_url = f"https://graph.facebook.com/{API_VERSION}"
        self.client = httpx.AsyncClient(timeout=30.0)

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }

    async def send_text(self, to: str, text: str):
        # WhatsApp text body limit is 4096 characters
        if len(text) > 4096:
            text = text[:4093] + "..."

        try:
            await self.client.post(
                f"{self.base_url}/{self.phone_number_id}/messages",
                headers=self._headers(),
                json={
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "text",
                    "text": {"body": text},
                },
            )
        except Exception:
            logger.exception(f"Failed to send text to {to}")

    async def send_image(self, to: str, image_bytes: bytes, caption: str = ""):
        try:
            upload_resp = await self.client.post(
                f"{self.base_url}/{self.phone_number_id}/media",
                headers={"Authorization": f"Bearer {self.access_token}"},
                files={"file": ("chart.png", image_bytes, "image/png")},
                data={"messaging_product": "whatsapp", "type": "image/png"},
            )
            media_id = upload_resp.json().get("id")
            if not media_id:
                logger.error(f"Media upload failed: {upload_resp.text}")
                await self.send_text(to, caption or "Could not send chart.")
                return

            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": "image",
                "image": {"id": media_id},
            }
            if caption:
                payload["image"]["caption"] = caption[:1024]

            await self.client.post(
                f"{self.base_url}/{self.phone_number_id}/messages",
                headers=self._headers(),
                json=payload,
            )
        except Exception:
            logger.exception(f"Failed to send image to {to}")
            await self.send_text(to, caption or "Could not send chart.")

    async def download_media(self, media_id: str) -> tuple[bytes, str]:
        meta_resp = await self.client.get(
            f"{self.base_url}/{media_id}",
            headers={"Authorization": f"Bearer {self.access_token}"},
        )
        meta = meta_resp.json()
        media_url = meta["url"]
        mime_type = meta.get("mime_type", "application/octet-stream")

        file_resp = await self.client.get(
            media_url,
            headers={"Authorization": f"Bearer {self.access_token}"},
        )
        return file_resp.content, mime_type

    async def mark_as_read(self, message_id: str):
        try:
            await self.client.post(
                f"{self.base_url}/{self.phone_number_id}/messages",
                headers=self._headers(),
                json={
                    "messaging_product": "whatsapp",
                    "status": "read",
                    "message_id": message_id,
                },
            )
        except Exception:
            logger.exception(f"Failed to mark message {message_id} as read")

    async def close(self):
        await self.client.aclose()
