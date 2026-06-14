from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from email_assistant.graph import run_assistant
from email_assistant.heuristics import parse_email_text
from email_assistant.providers.gmail import GmailProvider, GmailProviderError
from email_assistant.schemas import EmailMessage

app = typer.Typer(help="PowerMail AI: Groq + LangGraph email assistant.")
console = Console()


@app.command()
def analyze(path: Annotated[Path, typer.Argument(help="Text file containing an email.")]):
    """Analyze and triage an email file."""
    email = parse_email_text(path.read_text(encoding="utf-8"))
    result = run_assistant(email, force_draft=False)
    _print_result(result.model_dump())


@app.command()
def draft(
    path: Annotated[Path, typer.Argument(help="Text file containing an email.")],
    tone: Annotated[str | None, typer.Option(help="Reply tone.")] = None,
    instructions: Annotated[str | None, typer.Option(help="Extra drafting instructions.")] = None,
):
    """Analyze an email and write a reply draft."""
    email = parse_email_text(path.read_text(encoding="utf-8"))
    result = run_assistant(email, tone=tone, extra_instructions=instructions, force_draft=True)
    _print_result(result.model_dump())


@app.command("batch-demo")
def batch_demo(path: Annotated[Path, typer.Argument(help="JSON list of email objects.")]):
    """Run triage over a JSON inbox export."""
    raw_items = json.loads(path.read_text(encoding="utf-8"))
    emails = [EmailMessage.model_validate(item) for item in raw_items]

    table = Table(title="PowerMail AI Inbox Triage")
    table.add_column("Sender")
    table.add_column("Subject")
    table.add_column("Category")
    table.add_column("Priority")
    table.add_column("Needs Reply")

    for email in emails:
        result = run_assistant(email, force_draft=False)
        table.add_row(
            str(email.sender),
            email.subject,
            result.analysis.category.value,
            result.analysis.priority.value,
            "yes" if result.analysis.needs_reply else "no",
        )

    console.print(table)


@app.command("gmail-unread")
def gmail_unread(limit: Annotated[int, typer.Option(help="Maximum unread emails to fetch.")] = 10):
    """List unread Gmail messages after OAuth setup."""
    try:
        messages = GmailProvider().list_unread(limit=limit)
    except GmailProviderError as exc:
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc

    console.print_json(data=messages)


def _print_result(data: dict):
    analysis = data["analysis"]
    console.print(Panel(analysis["summary"], title="Summary", border_style="cyan"))
    console.print_json(data=analysis)
    if data.get("draft_reply"):
        console.print(Panel(data["draft_reply"], title="Draft Reply", border_style="green"))
    if data.get("next_steps"):
        next_steps = "\n".join(f"- {step}" for step in data["next_steps"])
        console.print(Panel(next_steps, title="Next Steps"))


if __name__ == "__main__":
    app()
