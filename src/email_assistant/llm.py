from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from email_assistant.config import get_settings
from email_assistant.prompts import ANALYSIS_PROMPT, DRAFT_PROMPT, SYSTEM_PROMPT
from email_assistant.schemas import EmailAnalysis, EmailMessage


def get_chat_model():
    settings = get_settings()
    if not settings.groq_api_key:
        if settings.strict_llm:
            raise RuntimeError("GROQ_API_KEY is required when POWERMAIL_STRICT_LLM=true.")
        return None

    from langchain_groq import ChatGroq

    return ChatGroq(
        model=settings.groq_model,
        temperature=0.2,
        max_retries=2,
        api_key=settings.groq_api_key,
    )


def analyze_with_llm(email: EmailMessage) -> EmailAnalysis | None:
    model = get_chat_model()
    if model is None:
        return None

    response = model.invoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=ANALYSIS_PROMPT.format(email_text=email.full_text)),
        ]
    )
    payload = _coerce_json(response.content)
    return EmailAnalysis.model_validate(payload)


def draft_with_llm(
    email: EmailMessage,
    analysis: EmailAnalysis,
    tone: str,
    extra_instructions: str | None = None,
) -> str | None:
    model = get_chat_model()
    if model is None:
        return None

    prompt = DRAFT_PROMPT.format(
        email_text=email.full_text,
        tone=tone,
        extra_instructions=extra_instructions or "None",
        analysis_json=analysis.model_dump_json(),
    )
    response = model.invoke([SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=prompt)])
    return str(response.content).strip()


def offline_draft(email: EmailMessage, analysis: EmailAnalysis, tone: str) -> str:
    greeting_name = str(email.sender).split("@", 1)[0].split(".")[0].title() or "there"
    action_line = ""
    if analysis.action_items:
        action_line = f"I will take care of: {analysis.action_items[0].task}."
    elif analysis.needs_reply:
        action_line = "I will review this and follow up with the next step."
    else:
        action_line = "Thanks for sending this over."

    urgency_line = ""
    if analysis.priority in {"high", "urgent"}:
        urgency_line = "I understand this is time-sensitive and will prioritize it."

    return "\n\n".join(
        part
        for part in [
            f"Hi {greeting_name},",
            action_line,
            urgency_line,
            "Best,\nPowerMail AI",
        ]
        if part
    )


def _coerce_json(content: Any) -> dict[str, Any]:
    if isinstance(content, dict):
        return content

    text = str(content).strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()

    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end >= start:
        text = text[start : end + 1]
    return json.loads(text)
