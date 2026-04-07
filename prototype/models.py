from pydantic import BaseModel, Field
from typing import Literal, Optional


VALID_CATEGORIES = Literal[
    "Food & Dining",
    "Transportation",
    "Shopping",
    "Bills & Utilities",
    "Entertainment",
    "Health & Medical",
    "Education",
    "Groceries",
    "Office Supplies",
    "Miscellaneous",
]


class ExpenseData(BaseModel):
    """Structured expense data extracted from user message."""
    vendor: str = Field(description="Store or business name")
    amount: float = Field(ge=0, description="Total amount spent")
    currency: str = Field(default="PKR", description="Currency code")
    category: VALID_CATEGORIES = Field(default="Miscellaneous", description="Expense category")
    date: str = Field(description="Date in YYYY-MM-DD format")
    payment_method: str = Field(default="Unknown", description="Cash, Card, Online, or Unknown")
    items: Optional[str] = Field(default=None, description="Brief list of items if mentioned")
    notes: Optional[str] = Field(default=None, description="Any extra context")


class UserIntent(BaseModel):
    """Determines what the user wants to do."""
    intent: Literal["log_expense", "undo", "history", "not_expense"] = Field(
        description="The user's intent"
    )
    message: Optional[str] = Field(
        default=None,
        description="The original message if intent is log_expense"
    )
