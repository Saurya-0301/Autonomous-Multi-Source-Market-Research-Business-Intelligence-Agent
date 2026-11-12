"""Explainable, rule-assisted evidence verification for Member 2's feature."""

import re
from collections import defaultdict
from datetime import datetime, timezone
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import AgentEvent, AuditFinding, AuditRun, Claim, EvidenceItem, PlanRevision, ResearchSession, ResearchTask
from app.schemas.audit import AuditClaimResponse, AuditFindingResponse, AuditRunResponse

NUMERIC_CLAIM = re.compile(
    r"(?P<value>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>%|percent|crore|million|billion|units|vehicles|sales)(?=\s|$|[.,;:])",
    re.IGNORECASE,
)
PERIOD = re.compile(r"\b(?:FY\s?)?(20\d{2}(?:[-/]\d{2})?)\b", re.IGNORECASE)


def audit_session(database_session: Session, session_id: str) -> AuditRunResponse:
    research_session = database_session.scalar(
        select(ResearchSession)
        .where(ResearchSession.id == session_id)
        .options(selectinload(ResearchSession.tasks).selectinload(ResearchTask.evidence_items))
    )
    if research_session is None:
        raise LookupError(session_id)

    evidence_items = [evidence for task in research_session.tasks for evidence in task.evidence_items]
    audit_run = AuditRun(
        research_session_id=research_session.id,
        status="running",
        summary={"evidence_items": len(evidence_items)},
    )
    database_session.add(audit_run)
    database_session.flush()

    claims = _extract_claims(database_session, audit_run, evidence_items, research_session.tasks)
    findings = _evaluate_claims(database_session, audit_run, claims)
    follow_up_tasks = _request_follow_up_research(database_session, research_session, claims)
    audit_run.status = "completed" if claims else "insufficient_evidence"
    audit_run.summary = {
        "evidence_items": len(evidence_items),
        "claims_extracted": len(claims),
        "verified_claims": sum(claim.verification_status == "verified" for claim in claims),
        "conflicting_claims": sum(claim.verification_status == "conflicting" for claim in claims),
        "unsupported_claims": sum(claim.verification_status == "unsupported" for claim in claims),
        "findings": len(findings),
    }
    database_session.add(
        AgentEvent(
            research_session_id=research_session.id,
            actor="auditor",
            event_type="audit_completed",
            message=f"Audited {len(evidence_items)} evidence items and extracted {len(claims)} numeric claims.",
            event_payload={"audit_run_id": audit_run.id, **audit_run.summary},
        )
    )
    if follow_up_tasks:
        database_session.add(
            AgentEvent(
                research_session_id=research_session.id,
                actor="auditor",
                event_type="audit_research_requested",
                message=f"Requested follow-up research for {len(follow_up_tasks)} task(s) with unsupported or conflicting claims.",
                event_payload={"task_ids": [task.id for task in follow_up_tasks], "audit_run_id": audit_run.id},
            )
        )
    database_session.commit()
    database_session.refresh(audit_run)
    return _to_response(audit_run, claims, findings)


def _request_follow_up_research(database_session: Session, research_session: ResearchSession, claims: list[Claim]) -> list[ResearchTask]:
    """Turn audit uncertainty into a durable, targeted re-planning decision."""
    task_by_id = {task.id: task for task in research_session.tasks}
    follow_up_tasks: list[ResearchTask] = []
    for claim in claims:
        if claim.verification_status not in {"unsupported", "conflicting"}:
            continue
        task = task_by_id[claim.evidence_item.research_task_id]
        if task.status == "needs_research" or task in follow_up_tasks:
            continue
        task.status = "needs_research"
        follow_up_tasks.append(task)

    if not follow_up_tasks:
        return []

    next_version = max((revision.version for revision in research_session.plan_revisions), default=0) + 1
    for task in follow_up_tasks:
        task.plan_version = next_version
    database_session.add(
        PlanRevision(
            research_session_id=research_session.id,
            version=next_version,
            rationale="Auditor requested additional corroboration after detecting unsupported or conflicting comparable claims.",
            plan_payload=[
                {
                    "title": task.title,
                    "description": task.description,
                    "priority": task.priority,
                    "status": task.status,
                    "audit_feedback": "Collect additional independent sources and resolve the cited evidence gap or conflict.",
                }
                for task in sorted(research_session.tasks, key=lambda item: item.priority)
            ],
        )
    )
    research_session.status = "needs_research"
    return follow_up_tasks


def _extract_claims(database_session: Session, audit_run: AuditRun, evidence_items: list[EvidenceItem], tasks: list[ResearchTask]) -> list[Claim]:
    task_by_id = {task.id: task for task in tasks}
    claims: list[Claim] = []
    for evidence in evidence_items:
        for sentence in _sentences(evidence.excerpt):
            match = NUMERIC_CLAIM.search(sentence)
            if match is None:
                continue
            raw_unit = match.group("unit").lower()
            task = task_by_id[evidence.research_task_id]
            claim = Claim(
                audit_run_id=audit_run.id,
                evidence_item_id=evidence.id,
                text=sentence[:2000],
                metric_key=_metric_key(sentence),
                numeric_value=float(match.group("value").replace(",", "")),
                unit="%" if raw_unit in {"%", "percent"} else raw_unit,
                period=_period(sentence),
                definition=_definition(sentence),
                verification_status="pending",
                quality_score=_source_quality(evidence, task),
            )
            database_session.add(claim)
            claims.append(claim)
    database_session.flush()
    return claims


def _evaluate_claims(database_session: Session, audit_run: AuditRun, claims: list[Claim]) -> list[AuditFinding]:
    findings: list[AuditFinding] = []
    by_metric: dict[str, list[Claim]] = defaultdict(list)
    for claim in claims:
        by_metric[claim.metric_key].append(claim)

    for metric, metric_claims in by_metric.items():
        comparable_groups: dict[tuple[str | None, str | None, str | None], list[Claim]] = defaultdict(list)
        for claim in metric_claims:
            comparable_groups[(claim.unit, claim.period, claim.definition)].append(claim)

        for group in comparable_groups.values():
            if len(group) == 1:
                group[0].verification_status = "unsupported"
                findings.append(_finding(audit_run, "evidence_gap", "medium", f"'{metric}' is supported by only one comparable source; additional research is required.", group))
                continue
            values = [claim.numeric_value for claim in group if claim.numeric_value is not None]
            if len(values) < 2:
                continue
            difference = (max(values) - min(values)) / max(abs(max(values)), 1)
            if difference > 0.15:
                for claim in group:
                    claim.verification_status = "conflicting"
                    claim.quality_score = min(100, claim.quality_score + 10)
                findings.append(_finding(audit_run, "conflict", "high", f"Comparable '{metric}' claims differ by more than 15%; review the cited sources before reporting the statistic.", group))
            else:
                for claim in group:
                    claim.verification_status = "verified"
                    claim.quality_score = min(100, claim.quality_score + 20)
                findings.append(_finding(audit_run, "corroborated", "low", f"Multiple sources corroborate the '{metric}' claim for the same unit, period, and definition.", group))

        if len(comparable_groups) > 1:
            findings.append(_finding(audit_run, "context_difference", "info", f"'{metric}' claims use different dates, units, or definitions, so they are not treated as a direct contradiction.", metric_claims))

    if not claims:
        findings.append(_finding(audit_run, "evidence_gap", "medium", "No numeric claims could be extracted from the available evidence. Request more specific source material.", []))

    for finding in findings:
        database_session.add(finding)
    database_session.flush()
    return findings


def _finding(audit_run: AuditRun, category: str, severity: str, explanation: str, claims: list[Claim]) -> AuditFinding:
    return AuditFinding(audit_run_id=audit_run.id, category=category, severity=severity, explanation=explanation, claim_ids=[claim.id for claim in claims])


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def _metric_key(text: str) -> str:
    lowered = text.lower()
    if "market share" in lowered:
        return "market_share"
    if "growth" in lowered or "%" in lowered or "percent" in lowered:
        return "growth_rate"
    if "market size" in lowered or "market value" in lowered:
        return "market_size"
    if "sales" in lowered or "sold" in lowered:
        return "sales_volume"
    return "numeric_statistic"


def _period(text: str) -> str | None:
    match = PERIOD.search(text)
    return match.group(0).upper().replace(" ", "") if match else None


def _definition(text: str) -> str:
    lowered = text.lower()
    if "fy" in lowered or "financial year" in lowered:
        return "financial_year"
    if "calendar year" in lowered:
        return "calendar_year"
    if "two-wheeler" in lowered or "2-wheeler" in lowered:
        return "two_wheeler_segment"
    return "unspecified_scope"


def _source_quality(evidence: EvidenceItem, task: ResearchTask) -> float:
    domain = (urlparse(evidence.source_url).netloc or "").lower()
    authority = 35 if domain.endswith(".gov.in") or domain.endswith(".gov") else 28 if domain.endswith(".edu") or domain.endswith(".org") else 18
    if evidence.published_at is None:
        recency = 8
    else:
        published_at = evidence.published_at.replace(tzinfo=timezone.utc) if evidence.published_at.tzinfo is None else evidence.published_at
        age_days = (datetime.now(timezone.utc) - published_at).days
        recency = 25 if age_days <= 365 else 17 if age_days <= 1095 else 8
    task_terms = {word for word in re.findall(r"[a-z]{4,}", task.title.lower())}
    excerpt_terms = set(re.findall(r"[a-z]{4,}", evidence.excerpt.lower()))
    relevance = 25 if task_terms & excerpt_terms else 12
    return float(min(100, authority + recency + relevance))


def _to_response(audit_run: AuditRun, claims: list[Claim], findings: list[AuditFinding]) -> AuditRunResponse:
    evidence_by_claim = {claim.id: claim.evidence_item for claim in claims}
    return AuditRunResponse(
        id=audit_run.id,
        status=audit_run.status,
        summary=audit_run.summary,
        created_at=audit_run.created_at,
        claims=[AuditClaimResponse(id=claim.id, text=claim.text, metric_key=claim.metric_key, numeric_value=claim.numeric_value, unit=claim.unit, period=claim.period, definition=claim.definition, verification_status=claim.verification_status, quality_score=claim.quality_score, source_url=evidence_by_claim[claim.id].source_url) for claim in claims],
        findings=[AuditFindingResponse(category=finding.category, severity=finding.severity, explanation=finding.explanation, claim_ids=finding.claim_ids) for finding in findings],
    )
