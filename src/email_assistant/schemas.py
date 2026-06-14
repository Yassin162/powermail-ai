from enum import StrEnum
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class Priority(StrEnum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class Category(StrEnum):
    action_required = "action_required"
    meeting = "meeting"
    customer_support = "customer_support"
    sales = "sales"
    finance = "finance"
    newsletter = "newsletter"
    personal = "personal"
    spam = "spam"
    other = "other"


class EmailMessage(BaseModel):
    sender: EmailStr | str = "unknown@example.com"
    subject: str = Field(default="", max_length=300)
    body: str = Field(default="", max_length=30000)
    received_at: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def full_text(self) -> str:
        return f"From: {self.sender}\nSubject: {self.subject}\n\n{self.body}".strip()


class ActionItem(BaseModel):
    task: str
    owner: str | None = None
    due: str | None = None


class EmailAnalysis(BaseModel):
    category: Category = Category.other
    priority: Priority = Priority.normal
    sentiment: str = "neutral"
    summary: str
    reasoning: str
    action_items: list[ActionItem] = Field(default_factory=list)
    suggested_labels: list[str] = Field(default_factory=list)
    needs_reply: bool = False
    risk_flags: list[str] = Field(default_factory=list)


class DraftRequest(BaseModel):
    email: EmailMessage
    tone: str | None = None
    extra_instructions: str | None = None


class AssistantResult(BaseModel):
    email: EmailMessage
    analysis: EmailAnalysis
    draft_reply: str | None = None
    next_steps: list[str] = Field(default_factory=list)
    used_llm: bool = False
    trace_hint: str | None = None
