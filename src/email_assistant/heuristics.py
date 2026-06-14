from __future__ import annotations

import re

from email_assistant.schemas import ActionItem, Category, EmailAnalysis, EmailMessage, Priority

URGENT_TERMS = {
    "urgent",
    "asap",
    "today",
    "immediately",
    "deadline",
    "blocked",
    "critical",
    "approve",
}
LOW_VALUE_TERMS = {"newsletter", "unsubscribe", "promotion", "digest", "webinar"}
MEETING_TERMS = {"meeting", "call", "sync", "calendar", "schedule", "invite"}
FINANCE_TERMS = {"invoice", "payment", "receipt", "billing", "refund"}
SALES_TERMS = {"demo", "pricing", "proposal", "partnership", "contract"}
SUPPORT_TERMS = {"bug", "issue", "broken", "error", "help", "support"}


def parse_email_text(raw_text: str) -> EmailMessage:
    sender = "unknown@example.com"
    subject = ""
    body_lines: list[str] = []

    for line in raw_text.splitlines():
        lower = line.lower()
        if lower.startswith("from:"):
            sender = line.split(":", 1)[1].strip() or sender
        elif lower.startswith("subject:"):
            subject = line.split(":", 1)[1].strip()
        else:
            body_lines.append(line)

    return EmailMessage(sender=sender, subject=subject, body="\n".join(body_lines).strip())


def analyze_with_heuristics(email: EmailMessage) -> EmailAnalysis:
    text = f"{email.subject} {email.body}".lower()
    words = set(re.findall(r"[a-z0-9']+", text))

    category = Category.other
    if words & LOW_VALUE_TERMS:
        category = Category.newsletter
    if words & MEETING_TERMS:
        category = Category.meeting
    if words & FINANCE_TERMS:
        category = Category.finance
    if words & SALES_TERMS:
        category = Category.sales
    if words & SUPPORT_TERMS:
        category = Category.customer_support
    if {"review", "approve", "send", "confirm", "respond"} & words:
        category = Category.action_required

    urgent_hits = sorted(words & URGENT_TERMS)
    if {"urgent", "asap", "immediately", "critical"} & words:
        priority = Priority.urgent
    elif urgent_hits:
        priority = Priority.high
    elif category == Category.newsletter:
        priority = Priority.low
    else:
        priority = Priority.normal

    needs_reply = category in {
        Category.action_required,
        Category.meeting,
        Category.customer_support,
        Category.sales,
        Category.personal,
    }

    summary = _first_sentence(email.body) or email.subject or "No readable content found."
    action_items = _extract_action_items(email)
    labels = [category.value, priority.value]
    risk_flags = []
    if "legal" in words or "contract" in words:
        risk_flags.append("Review legal or contractual language before replying.")
    if "password" in words or "wire" in words:
        risk_flags.append("Potential security-sensitive request.")

    return EmailAnalysis(
        category=category,
        priority=priority,
        sentiment="neutral",
        summary=summary,
        reasoning=f"Heuristic analysis found category={category.value}, priority={priority.value}.",
        action_items=action_items,
        suggested_labels=labels,
        needs_reply=needs_reply,
        risk_flags=risk_flags,
    )


def make_next_steps(analysis: EmailAnalysis) -> list[str]:
    steps: list[str] = []
    if analysis.priority in {Priority.high, Priority.urgent}:
        steps.append("Handle before lower-priority inbox items.")
    if analysis.needs_reply:
        steps.append("Review the drafted reply and send after human approval.")
    if analysis.action_items:
        steps.append("Convert extracted action items into tasks.")
    if analysis.risk_flags:
        steps.append("Check risk flags before taking action.")
    return steps or ["Archive or label after review."]


def _extract_action_items(email: EmailMessage) -> list[ActionItem]:
    text = email.body.strip()
    candidates = re.findall(
        r"(?i)(?:can you|please|need you to|could you|would you)\s+([^.?]+)", text
    )
    items = [ActionItem(task=item.strip().capitalize()) for item in candidates[:3]]

    due_match = re.search(r"(?i)\b(by|before)\s+([^,.?]+)", text)
    if due_match and items:
        items[0].due = due_match.group(2).strip()
    return items


def _first_sentence(text: str) -> str:
    clean = " ".join(text.split())
    if not clean:
        return ""
    match = re.match(r"(.{1,220}?[.!?])(\s|$)", clean)
    if match:
        return match.group(1)
    return clean[:220]
