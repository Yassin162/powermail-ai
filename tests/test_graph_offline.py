from email_assistant.graph import run_assistant
from email_assistant.schemas import EmailMessage


def test_graph_runs_without_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    email = EmailMessage(
        sender="maya@example.com",
        subject="Approval needed today",
        body="Can you approve the launch email by 3 PM today?",
    )

    result = run_assistant(email, force_draft=True)

    assert result.analysis.needs_reply is True
    assert result.draft_reply
    assert result.used_llm is False
