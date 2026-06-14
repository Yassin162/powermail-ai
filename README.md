# PowerMail AI

PowerMail AI is a portfolio-ready email assistant that uses **Groq**, **LangChain**,
**LangGraph**, **LangSmith**, **FastAPI**, and optional **Gmail API** integration.
It triages emails, explains urgency, extracts action items, drafts replies, and
exposes everything through both an API and a CLI.

## Why This Looks Good On GitHub

- LangGraph workflow with explicit nodes for classification, analysis, actions, and drafting.
- Groq-backed LangChain chat model with a no-key offline demo fallback.
- LangSmith tracing support through environment variables.
- FastAPI endpoints for product-style integration.
- Typer CLI for local workflows and demos.
- Optional Gmail provider for listing unread mail and creating drafts.
- Tests, lint config, VS Code launch tasks, GitHub Actions, and Dockerfile.

## Architecture

```mermaid
flowchart LR
    Client["CLI / FastAPI / Gmail"] --> Graph["LangGraph Email Workflow"]
    Graph --> Classifier["Classify + Prioritize"]
    Graph --> Analyzer["Summarize + Extract Tasks"]
    Graph --> Drafter["Draft Reply"]
    Drafter --> Groq["Groq via ChatGroq"]
    Analyzer --> Groq
    Graph --> LangSmith["LangSmith Traces"]
```

## Quick Start

```powershell
cd outputs\powermail-ai
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
```

Add your keys to `.env`:

```env
GROQ_API_KEY=your_groq_key
LANGSMITH_TRACING=true
LANGSMITH_API_KEY=your_langsmith_key
LANGSMITH_PROJECT=powermail-ai
```

Run the API:

```powershell
uvicorn email_assistant.api:app --reload
```

Run the CLI:

```powershell
powermail analyze examples\demo_email.txt
powermail draft examples\demo_email.txt --tone "friendly and decisive"
```

Open API docs:

```text
http://127.0.0.1:8000/docs
```

## API Examples

Analyze an email:

```bash
curl -X POST http://127.0.0.1:8000/analyze \
  -H "Content-Type: application/json" \
  -d "{\"sender\":\"client@example.com\",\"subject\":\"Need launch approval\",\"body\":\"Can you approve the launch copy today?\"}"
```

Draft a reply:

```bash
curl -X POST http://127.0.0.1:8000/draft \
  -H "Content-Type: application/json" \
  -d "{\"email\":{\"sender\":\"client@example.com\",\"subject\":\"Need launch approval\",\"body\":\"Can you approve the launch copy today?\"},\"tone\":\"clear and helpful\"}"
```

## Gmail Setup

1. Create a Google Cloud project.
2. Enable the Gmail API.
3. Create an OAuth desktop client.
4. Save the client JSON as `credentials/client_secret.json`.
5. Keep `GOOGLE_CLIENT_SECRET_FILE` and `GOOGLE_TOKEN_FILE` in `.env`.

The first Gmail command will open a browser for OAuth consent:

```powershell
powermail gmail-unread --limit 5
```

## Environment Notes

PowerMail runs without keys by using deterministic local heuristics. To require
real Groq calls, set:

```env
POWERMAIL_STRICT_LLM=true
```

LangSmith tracing is enabled when `LANGSMITH_TRACING=true` and an API key is set.
The official docs currently describe project routing through `LANGSMITH_PROJECT`.

## Development

```powershell
pytest
ruff check .
```

## Roadmap Ideas

- Calendar conflict detection.
- CRM enrichment.
- Slack or Discord notifications.
- Human approval queue before sending replies.
- RAG memory over previous email threads.
