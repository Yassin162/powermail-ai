from email_assistant.heuristics import analyze_with_heuristics, parse_email_text
from email_assistant.schemas import Category, Priority


def test_parse_email_text_extracts_headers():
    email = parse_email_text("From: maya@example.com\nSubject: Launch\n\nPlease approve today.")

    assert email.sender == "maya@example.com"
    assert email.subject == "Launch"
    assert "approve" in email.body


def test_heuristics_marks_approval_today_high_priority():
    email = parse_email_text(
        "From: maya@example.com\nSubject: Approval needed\n\nCan you approve this today?"
    )

    analysis = analyze_with_heuristics(email)

    assert analysis.category == Category.action_required
    assert analysis.priority in {Priority.high, Priority.urgent}
    assert analysis.needs_reply is True
    assert analysis.action_items
