"""Autonomous Research State Evaluator, Gap Prioritizer, and Dynamic Replanner (Phase 6)."""

from datetime import datetime, timezone

from pydantic import BaseModel, Field

from app.core.limits import ResearchBudget
from app.intelligence.decision_engine.task_planner import PlannedTaskData
from app.models.intelligence import CompetitorModel, InsightModel
from app.models.knowledge import ClaimModel, EvidenceModel
from app.models.research import ResearchSessionModel, ResearchTaskModel
from app.models.sources import SourceModel

_SEVERITY_WEIGHT = {"high": 3.0, "medium": 2.0, "low": 1.0}


class ResearchGap(BaseModel):
    gap_id: str
    gap_type: str
    objective: str
    title: str
    description: str
    severity: str  # high, medium, low
    decision_criticality: float
    estimated_cost: int
    priority_score: float
    recommended_action: str
    target_query: str


class StateEvaluationReport(BaseModel):
    objective_coverage_ratio: float
    overall_confidence: float
    source_diversity_count: int
    outdated_evidence_count: int
    unresolved_conflicts_count: int
    unsupported_claims_count: int
    pending_tasks_count: int
    gaps: list[ResearchGap] = Field(default_factory=list)
    should_stop: bool
    stop_reason: str | None = None
    next_action: str


class ResearchStateSnapshot(BaseModel):
    """Immutable view of session state passed into ResearchStateEvaluator."""

    model_config = {"arbitrary_types_allowed": True}

    session: ResearchSessionModel
    tasks: list[ResearchTaskModel]
    sources: list[SourceModel]
    evidences: list[EvidenceModel]
    claims: list[ClaimModel]
    competitors: list[CompetitorModel]
    insights: list[InsightModel]
    budget: ResearchBudget
    elapsed_seconds: float


class ResearchStateEvaluator:
    """Evaluates research completeness, detects gaps, ranks priorities, and enforces stop conditions."""

    def evaluate(self, snapshot: ResearchStateSnapshot) -> StateEvaluationReport:
        spec = snapshot.session.specification
        objectives = spec.objectives if spec else []
        completed_objectives = {t.objective for t in snapshot.tasks if t.status == "completed"}
        coverage = (
            round(len(completed_objectives & set(objectives)) / max(len(objectives), 1), 2)
            if objectives
            else 0.0
        )

        unique_domains = {s.domain for s in snapshot.sources if not s.is_mock}
        if not unique_domains:
            unique_domains = {s.domain for s in snapshot.sources}

        now = datetime.now(timezone.utc)
        outdated_count = 0
        for ev in snapshot.evidences:
            if ev.published_at is None:
                continue
            dt = ev.published_at if ev.published_at.tzinfo else ev.published_at.replace(tzinfo=timezone.utc)
            if (now - dt).days > 730:
                outdated_count += 1

        conflicts_count = sum(1 for c in snapshot.claims if c.verification_status == "conflicting")
        unsupported_count = sum(1 for c in snapshot.claims if c.verification_status == "unsupported")
        pending_count = sum(1 for t in snapshot.tasks if t.status in {"pending", "needs_research"})

        raw_gaps = self.identify_gaps(snapshot)
        prioritized_gaps = self.prioritize_gaps(raw_gaps)
        next_action, should_stop, stop_reason = self.determine_next_action(
            snapshot,
            prioritized_gaps,
            objective_coverage=coverage,
        )

        return StateEvaluationReport(
            objective_coverage_ratio=coverage,
            overall_confidence=snapshot.session.overall_confidence or 0.0,
            source_diversity_count=len(unique_domains),
            outdated_evidence_count=outdated_count,
            unresolved_conflicts_count=conflicts_count,
            unsupported_claims_count=unsupported_count,
            pending_tasks_count=pending_count,
            gaps=prioritized_gaps,
            should_stop=should_stop,
            stop_reason=stop_reason,
            next_action=next_action,
        )

    def identify_gaps(self, snapshot: ResearchStateSnapshot) -> list[ResearchGap]:
        spec = snapshot.session.specification
        industry = spec.industry.replace("_", " ") if spec else "target market"
        geography = spec.geography if spec else "Global"
        horizon = spec.time_horizon if spec else "2027"
        objectives = spec.objectives if spec else []

        gaps: list[ResearchGap] = []

        # 1. Pending / needs_research tasks already in queue
        pending_tasks = [t for t in snapshot.tasks if t.status in {"pending", "needs_research"}]
        if pending_tasks:
            gaps.append(
                ResearchGap(
                    gap_id="gap-pending-tasks",
                    gap_type="pending_tasks",
                    objective=pending_tasks[0].objective,
                    title=f"{len(pending_tasks)} planned task(s) awaiting execution",
                    description="Queued tasks have not yet collected enough independent sources.",
                    severity="high",
                    decision_criticality=0.95,
                    estimated_cost=1,
                    priority_score=0.0,
                    recommended_action="execute_pending_tasks",
                    target_query=pending_tasks[0].search_queries[0]
                    if pending_tasks[0].search_queries
                    else pending_tasks[0].title,
                )
            )

        # 2. Missing objectives not covered by any completed task
        completed_objectives = {t.objective for t in snapshot.tasks if t.status == "completed"}
        for obj in objectives:
            if obj not in completed_objectives and not any(t.objective == obj for t in pending_tasks):
                gaps.append(
                    ResearchGap(
                        gap_id=f"gap-obj-{obj}",
                        gap_type="missing_objective",
                        objective=obj,
                        title=f"Uncovered research objective: {obj.replace('_', ' ')}",
                        description=f"No completed research task satisfies the '{obj}' objective.",
                        severity="high",
                        decision_criticality=0.90,
                        estimated_cost=1,
                        priority_score=0.0,
                        recommended_action="research_policy" if obj == "regulatory_environment" else "search_additional_sources",
                        target_query=f"{industry} {obj.replace('_', ' ')} {geography} {horizon}",
                    )
                )

        # 3. Contradictory claims requiring resolution
        conflicting_claims = [c for c in snapshot.claims if c.verification_status == "conflicting"]
        if conflicting_claims:
            metrics = sorted({c.metric_key for c in conflicting_claims})
            gaps.append(
                ResearchGap(
                    gap_id="gap-conflicts",
                    gap_type="contradictory_evidence",
                    objective="market_size" if "market_size" in metrics else "market_growth",
                    title=f"Resolve {len(conflicting_claims)} conflicting claim(s)",
                    description=f"Comparable claims for {', '.join(metrics)} diverge by >15%.",
                    severity="high",
                    decision_criticality=0.92,
                    estimated_cost=1,
                    priority_score=0.0,
                    recommended_action="resolve_contradiction",
                    target_query=f"{industry} {' '.join(metrics)} {geography} official statistics {horizon}",
                )
            )

        # 4. Low-confidence or unsupported claims
        low_conf_claims = [
            c
            for c in snapshot.claims
            if c.verification_status == "unsupported" or c.confidence_score < 0.6
        ]
        if low_conf_claims:
            sample = low_conf_claims[0]
            gaps.append(
                ResearchGap(
                    gap_id="gap-low-confidence",
                    gap_type="low_confidence_claim",
                    objective="market_growth",
                    title=f"Corroborate {len(low_conf_claims)} low-confidence or single-source claim(s)",
                    description="Key numeric claims lack independent multi-source corroboration.",
                    severity="medium",
                    decision_criticality=0.80,
                    estimated_cost=1,
                    priority_score=0.0,
                    recommended_action="search_additional_sources",
                    target_query=f"{industry} {sample.metric_key.replace('_', ' ')} {geography} independent report {horizon}",
                )
            )

        # 5. Historical time-series gap (< 3 distinct years in market_size claims)
        size_years = {c.period for c in snapshot.claims if c.metric_key == "market_size" and c.period}
        if len(size_years) < 3 and snapshot.sources:
            gaps.append(
                ResearchGap(
                    gap_id="gap-historical-series",
                    gap_type="missing_historical_series",
                    objective="market_size",
                    title="Insufficient historical series for statistical forecasting",
                    description=f"Only {len(size_years)} distinct period(s) available; 3+ needed for time-series regression.",
                    severity="medium",
                    decision_criticality=0.72,
                    estimated_cost=2,
                    priority_score=0.0,
                    recommended_action="fetch_historical_series",
                    target_query=f"{industry} market size historical data 2022 2023 2024 2025 {geography}",
                )
            )

        # 6. Insufficient source diversity
        distinct_domains = {s.domain for s in snapshot.sources}
        if snapshot.sources and len(distinct_domains) < 2:
            gaps.append(
                ResearchGap(
                    gap_id="gap-source-diversity",
                    gap_type="insufficient_source_diversity",
                    objective=objectives[0] if objectives else "market_size",
                    title="Insufficient source diversity",
                    description="Collected evidence originates from fewer than 2 distinct domains.",
                    severity="medium",
                    decision_criticality=0.75,
                    estimated_cost=1,
                    priority_score=0.0,
                    recommended_action="search_additional_sources",
                    target_query=f"{industry} industry association government report {geography} {horizon}",
                )
            )

        # 7. Outdated evidence (> 2 years old)
        now = datetime.now(timezone.utc)
        outdated = [
            ev
            for ev in snapshot.evidences
            if ev.published_at is not None
            and (now - (ev.published_at if ev.published_at.tzinfo else ev.published_at.replace(tzinfo=timezone.utc))).days > 730
        ]
        if outdated:
            gaps.append(
                ResearchGap(
                    gap_id="gap-outdated-evidence",
                    gap_type="outdated_evidence",
                    objective="technology_trends",
                    title=f"Refresh {len(outdated)} outdated evidence record(s) (>2 years old)",
                    description="Recent market shifts require current-year sources.",
                    severity="low",
                    decision_criticality=0.60,
                    estimated_cost=1,
                    priority_score=0.0,
                    recommended_action="investigate_trend",
                    target_query=f"{industry} latest trends market update 2025 2026 {geography}",
                )
            )

        # 8. Competitors lacking direct evidence
        for comp in snapshot.competitors:
            if not comp.supporting_evidence_ids:
                gaps.append(
                    ResearchGap(
                        gap_id=f"gap-comp-{comp.name.lower().replace(' ', '-')}",
                        gap_type="competitor_data_gap",
                        objective="competitive_landscape",
                        title=f"Missing direct evidence for competitor: {comp.name}",
                        description=f"No source excerpts currently back {comp.name}'s positioning or financials.",
                        severity="medium",
                        decision_criticality=0.78,
                        estimated_cost=1,
                        priority_score=0.0,
                        recommended_action="research_company",
                        target_query=f"{comp.name} {industry} {geography} revenue products pricing market share",
                    )
                )

        return gaps

    def prioritize_gaps(self, gaps: list[ResearchGap]) -> list[ResearchGap]:
        scored: list[ResearchGap] = []
        for gap in gaps:
            weight = _SEVERITY_WEIGHT.get(gap.severity, 1.0)
            score = round((weight * gap.decision_criticality) / max(gap.estimated_cost, 1), 3)
            scored.append(gap.model_copy(update={"priority_score": score}))
        scored.sort(key=lambda item: item.priority_score, reverse=True)
        return scored

    def determine_next_action(
        self,
        snapshot: ResearchStateSnapshot,
        prioritized_gaps: list[ResearchGap],
        *,
        objective_coverage: float,
    ) -> tuple[str, bool, str | None]:
        budget = snapshot.budget
        session = snapshot.session

        if snapshot.elapsed_seconds >= budget.max_duration_seconds:
            return "stop_and_synthesize", True, "time_budget_exceeded"
        if (session.tokens_used or 0) >= budget.max_tokens:
            return "stop_and_synthesize", True, "token_budget_exceeded"

        # If pending tasks exist, we can still execute them as long as iteration budget isn't exceeded
        pending_gap = next((g for g in prioritized_gaps if g.gap_type == "pending_tasks"), None)
        if pending_gap is not None:
            if session.current_iteration > budget.max_iterations:
                return "stop_and_synthesize", True, "max_iterations_reached"
            return "execute_pending_tasks", False, None

        # Replanning requires both iteration capacity AND task budget capacity
        if session.current_iteration >= budget.max_iterations:
            return "stop_and_synthesize", True, "max_iterations_reached"
        if len(snapshot.tasks) >= budget.max_tasks:
            return "stop_and_synthesize", True, "max_tasks_budget_reached"

        high_or_medium_gaps = [g for g in prioritized_gaps if g.severity in {"high", "medium"}]
        if (
            not high_or_medium_gaps
            and objective_coverage >= 0.8
            and (session.overall_confidence or 0.0) >= 0.70
        ):
            return "stop_and_synthesize", True, "sufficient_evidence_collected"

        if not prioritized_gaps:
            return "stop_and_synthesize", True, "no_actionable_gaps_remaining"

        return prioritized_gaps[0].recommended_action, False, None


class DynamicReplanner:
    """Generates non-duplicate, targeted follow-up tasks from prioritized research gaps."""

    def create_followup_tasks(
        self,
        *,
        gaps: list[ResearchGap],
        existing_tasks: list[ResearchTaskModel],
        remaining_task_budget: int,
        max_new_tasks: int = 3,
    ) -> list[PlannedTaskData]:
        if remaining_task_budget <= 0:
            return []

        existing_queries = {q.lower() for t in existing_tasks for q in t.search_queries}
        existing_titles = {t.title.lower() for t in existing_tasks}
        next_priority = max((t.priority for t in existing_tasks), default=0) + 1

        new_tasks: list[PlannedTaskData] = []
        cap = min(remaining_task_budget, max_new_tasks)

        for gap in gaps:
            if len(new_tasks) >= cap:
                break
            if gap.gap_type == "pending_tasks":
                continue
            if gap.title.lower() in existing_titles or gap.target_query.lower() in existing_queries:
                continue

            new_tasks.append(
                PlannedTaskData(
                    objective=gap.objective,
                    title=gap.title[:255],
                    description=f"[Autonomous Replan] {gap.description}",
                    task_type=gap.recommended_action,
                    search_queries=[
                        gap.target_query,
                        f"{gap.target_query} authoritative report",
                    ],
                    target_source_types=["government_publication", "industry_report", "investor_report"],
                    priority=next_priority,
                )
            )
            existing_titles.add(gap.title.lower())
            existing_queries.add(gap.target_query.lower())
            next_priority += 1

        return new_tasks
