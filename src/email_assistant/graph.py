from __future__ import annotations

from typing import NotRequired, TypedDict

from langgraph.graph import END, START, StateGraph

from email_assistant.config import get_settings
from email_assistant.heuristics import analyze_with_heuristics, make_next_steps
from email_assistant.llm import analyze_with_llm, draft_with_llm, offline_draft
from email_assistant.schemas import AssistantResult, EmailAnalysis, EmailMessage


class EmailState(TypedDict):
    email: EmailMessage
    tone: NotRequired[str | None]
    extra_instructions: NotRequired[str | None]
    analysis: NotRequired[EmailAnalysis]
    draft_reply: NotRequired[str | None]
    next_steps: NotRequired[list[str]]
    used_llm: NotRequired[bool]
    trace_hint: NotRequired[str | None]


def build_email_graph():
    workflow = StateGraph(EmailState)
    workflow.add_node("analyze", analyze_node)
    workflow.add_node("plan", plan_node)
    workflow.add_node("draft", draft_node)

    workflow.add_edge(START, "analyze")
    workflow.add_edge("analyze", "plan")
    workflow.add_conditional_edges(
        "plan",
        should_draft,
        {
            "draft": "draft",
            "finish": END,
        },
    )
    workflow.add_edge("draft", END)
    return workflow.compile()


def run_assistant(
    email: EmailMessage,
    tone: str | None = None,
    extra_instructions: str | None = None,
    force_draft: bool = False,
) -> AssistantResult:
    graph = build_email_graph()
    state = graph.invoke(
        {
            "email": email,
            "tone": tone,
            "extra_instructions": extra_instructions,
            "draft_reply": "" if force_draft else None,
        }
    )
    return AssistantResult(
        email=state["email"],
        analysis=state["analysis"],
        draft_reply=state.get("draft_reply"),
        next_steps=state.get("next_steps", []),
        used_llm=state.get("used_llm", False),
        trace_hint=state.get("trace_hint"),
    )


def analyze_node(state: EmailState) -> EmailState:
    used_llm = False
    try:
        analysis = analyze_with_llm(state["email"])
        used_llm = analysis is not None
    except Exception as exc:
        if get_settings().strict_llm:
            raise
        analysis = None
        state["trace_hint"] = f"LLM analysis failed; used offline fallback. Reason: {exc}"

    if analysis is None:
        analysis = analyze_with_heuristics(state["email"])

    return {"analysis": analysis, "used_llm": used_llm, **_trace_hint(state)}


def plan_node(state: EmailState) -> EmailState:
    analysis = state["analysis"]
    return {"next_steps": make_next_steps(analysis)}


def draft_node(state: EmailState) -> EmailState:
    settings = get_settings()
    tone = state.get("tone") or settings.default_tone
    analysis = state["analysis"]
    used_llm = bool(state.get("used_llm", False))

    try:
        draft = draft_with_llm(
            state["email"],
            analysis,
            tone=tone,
            extra_instructions=state.get("extra_instructions"),
        )
        if draft is not None:
            used_llm = True
    except Exception as exc:
        if settings.strict_llm:
            raise
        draft = None
        state["trace_hint"] = f"LLM draft failed; used offline fallback. Reason: {exc}"

    if draft is None:
        draft = offline_draft(state["email"], analysis, tone)

    return {"draft_reply": draft, "used_llm": used_llm, **_trace_hint(state)}


def should_draft(state: EmailState) -> str:
    if state.get("draft_reply") == "":
        return "draft"
    if state["analysis"].needs_reply:
        return "draft"
    return "finish"


def _trace_hint(state: EmailState) -> dict[str, str]:
    if "trace_hint" in state and state["trace_hint"]:
        return {"trace_hint": state["trace_hint"]}
    return {}
