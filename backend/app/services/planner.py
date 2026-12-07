"""Gemini-backed task decomposition with a deterministic recovery fallback."""

import json
from dataclasses import asdict, dataclass

from app.core.llm_client import generate_json_text


@dataclass(frozen=True)
class PlannedTask:
    title: str
    description: str
    priority: int


@dataclass(frozen=True)
class PlanningResult:
    tasks: list[PlannedTask]
    rationale: str
    mode: str


def build_initial_plan(query: str, api_key: str | None = None, model: str = "gemini-flash-lite-latest") -> PlanningResult:
    """Generate a plan with Gemini, then recover to a local plan if unavailable."""
    if api_key:
        try:
            return _build_gemini_plan(query, api_key, model)
        except Exception as error:  # The fallback preserves a usable workflow after provider failures.
            fallback = _fallback_plan(query)
            return PlanningResult(
                tasks=fallback,
                rationale=f"Gemini planning failed ({type(error).__name__}); created a local recovery plan.",
                mode="fallback_after_gemini_error",
            )

    return PlanningResult(
        tasks=_fallback_plan(query),
        rationale="Created a local starter plan because Gemini is not configured.",
        mode="offline_fallback",
    )


def serialise_plan(tasks: list[PlannedTask]) -> list[dict[str, object]]:
    return [asdict(task) for task in tasks]


def _build_gemini_plan(query: str, api_key: str, model: str) -> PlanningResult:
    prompt = f"""
You are the Planner in an evidence-first market research system.
Decompose this business question into 4 to 7 non-overlapping, searchable tasks:
{query!r}

Return JSON only, with this exact shape:
{{"rationale":"short explanation","tasks":[{{"title":"...","description":"...","priority":1}}]}}

Priorities must be consecutive integers starting from 1. Include market sizing, policy or context,
competitors, ecosystem constraints, and risks/opportunities when relevant. Do not make factual claims.
""".strip()
    raw_text, used_provider = generate_json_text(
        prompt,
        api_key=api_key,
        model=model,
    )
    payload = _parse_json_response(raw_text)
    tasks = _validate_tasks(payload.get("tasks"))
    rationale = str(payload.get("rationale", f"{used_provider} decomposed the research question."))[:1000]
    return PlanningResult(tasks=tasks, rationale=rationale, mode=used_provider)


def _parse_json_response(text: str) -> dict[str, object]:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = candidate.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    parsed = json.loads(candidate)
    if not isinstance(parsed, dict):
        raise ValueError("Gemini did not return a JSON object")
    return parsed


def _validate_tasks(raw_tasks: object) -> list[PlannedTask]:
    if not isinstance(raw_tasks, list) or not 4 <= len(raw_tasks) <= 7:
        raise ValueError("Gemini must return 4 to 7 tasks")

    tasks: list[PlannedTask] = []
    for index, raw_task in enumerate(raw_tasks, start=1):
        if not isinstance(raw_task, dict):
            raise ValueError("Every task must be an object")
        title = str(raw_task.get("title", "")).strip()[:255]
        description = str(raw_task.get("description", "")).strip()[:2000]
        if not title or not description:
            raise ValueError("Every task needs a title and description")
        tasks.append(PlannedTask(title=title, description=description, priority=index))
    return tasks


def _fallback_plan(query: str) -> list[PlannedTask]:
    topic = "Indian EV market" if "ev" in query.lower() or "electric vehicle" in query.lower() else "target market"
    return [
        PlannedTask("Market size and growth", f"Measure the current size, growth rate, and forecast for the {topic}.", 1),
        PlannedTask("Policy and incentives", f"Identify regulations, subsidies, and policy changes affecting the {topic}.", 2),
        PlannedTask("Competitor landscape", f"Compare leading companies, products, market positions, and strategic moves in the {topic}.", 3),
        PlannedTask("Infrastructure and ecosystem", f"Assess supporting infrastructure, suppliers, and adoption constraints for the {topic}.", 4),
        PlannedTask("Risks and opportunities", f"Synthesize commercial risks, unmet needs, and actionable opportunities in the {topic}.", 5),
    ]
