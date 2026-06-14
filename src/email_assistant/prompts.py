SYSTEM_PROMPT = """You are PowerMail AI, an executive-grade email assistant.
Be precise, practical, and honest. Never invent facts not present in the email.
Return compact JSON when asked for JSON."""

ANALYSIS_PROMPT = """Analyze this email and return JSON with exactly these keys:
category, priority, sentiment, summary, reasoning, action_items, suggested_labels,
needs_reply, risk_flags.

Valid categories: action_required, meeting, customer_support, sales, finance,
newsletter, personal, spam, other.
Valid priorities: low, normal, high, urgent.
action_items must be a list of objects with task, owner, and due.

Email:
{email_text}
"""

DRAFT_PROMPT = """Write a reply to the email below.

Tone: {tone}
Extra instructions: {extra_instructions}

Rules:
- Keep it professional and useful.
- Be specific about next steps.
- Do not promise anything the sender did not ask for.
- Do not claim that work is finished, reviewed, sent, or approved unless the
  email explicitly says it already happened.
- If approval, review, payment, or legal judgment is requested, say you will
  review it and follow up after human confirmation.
- Do not include a subject line.

Email:
{email_text}

Analysis:
{analysis_json}
"""
