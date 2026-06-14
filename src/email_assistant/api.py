from fastapi import FastAPI, HTTPException

from email_assistant.graph import run_assistant
from email_assistant.providers.gmail import GmailProvider, GmailProviderError
from email_assistant.schemas import AssistantResult, DraftRequest, EmailMessage

app = FastAPI(
    title="PowerMail AI",
    description="Groq + LangChain + LangGraph email assistant API.",
    version="0.1.0",
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "powermail-ai"}


@app.post("/analyze", response_model=AssistantResult)
def analyze(email: EmailMessage) -> AssistantResult:
    return run_assistant(email, force_draft=False)


@app.post("/draft", response_model=AssistantResult)
def draft(request: DraftRequest) -> AssistantResult:
    return run_assistant(
        request.email,
        tone=request.tone,
        extra_instructions=request.extra_instructions,
        force_draft=True,
    )


@app.get("/gmail/unread")
def gmail_unread(limit: int = 10):
    try:
        return GmailProvider().list_unread(limit=limit)
    except GmailProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/gmail/draft")
def gmail_create_draft(request: DraftRequest):
    result = run_assistant(
        request.email,
        tone=request.tone,
        extra_instructions=request.extra_instructions,
        force_draft=True,
    )
    try:
        draft_id = GmailProvider().create_draft(
            to=str(request.email.sender),
            subject=f"Re: {request.email.subject}",
            body=result.draft_reply or "",
        )
    except GmailProviderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"draft_id": draft_id, "assistant_result": result}
