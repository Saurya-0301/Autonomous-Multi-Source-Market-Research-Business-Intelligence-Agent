"""Confidence & Evidence Intelligence Engine with source-independence detection."""

from collections import defaultdict
from datetime import datetime, timezone
import re

from pydantic import BaseModel

from app.models.knowledge import ClaimModel, EvidenceModel
from app.models.sources import SourceModel


class ClaimConfidenceAssessment(BaseModel):
    claim_id: str
    verification_status: str
    confidence_score: float
    confidence_level: str
    evidence_count: int
    independent_sources: int
    contradictions: int
    reasoning: str


class ConfidenceEvaluationSummary(BaseModel):
    overall_confidence: float
    total_claims: int
    verified_claims: int
    conflicting_claims: int
    unsupported_claims: int
    context_differences: int
    assessments: list[ClaimConfidenceAssessment]


class ConfidenceEvaluator:
    """Evaluates claims across credibility, recency, independence, corroboration, and conflict."""

    def evaluate_claims(
        self,
        *,
        claims: list[ClaimModel],
        sources_by_id: dict[str, SourceModel],
    ) -> ConfidenceEvaluationSummary:
        """Score every claim and detect corroboration vs conflicts among independent sources."""
        if not claims:
            return ConfidenceEvaluationSummary(
                overall_confidence=0.0,
                total_claims=0,
                verified_claims=0,
                conflicting_claims=0,
                unsupported_claims=0,
                context_differences=0,
                assessments=[],
            )

        by_metric: dict[str, list[ClaimModel]] = defaultdict(list)
        for claim in claims:
            by_metric[claim.metric_key].append(claim)

        context_differences = 0
        claim_status_notes: dict[str, tuple[str, int, int, str]] = {}

        for metric_key, metric_claims in by_metric.items():
            comparable_groups: dict[tuple[str | None, str | None, str | None], list[ClaimModel]] = defaultdict(list)
            for claim in metric_claims:
                comparable_groups[(claim.unit, claim.period, claim.scope_definition)].append(claim)

            if len(comparable_groups) > 1:
                context_differences += 1

            for group in comparable_groups.values():
                indep_count, raw_count = self._count_independent_sources(group, sources_by_id)
                values = [c.numeric_value for c in group if c.numeric_value is not None]

                if indep_count <= 1 or len(values) < 2:
                    for claim in group:
                        note = (
                            f"Only {indep_count} independent source(s) out of {raw_count} citation(s) "
                            f"for comparable '{metric_key}' claims; corroboration required."
                        )
                        claim_status_notes[claim.id] = ("unsupported", indep_count, 0, note)
                    continue

                spread = (max(values) - min(values)) / max(abs(max(values)), 1e-9)
                if spread > 0.15:
                    for claim in group:
                        note = (
                            f"Comparable '{metric_key}' values diverge by {round(spread * 100, 1)}% "
                            f"across {indep_count} independent sources."
                        )
                        claim_status_notes[claim.id] = ("conflicting", indep_count, len(group) - 1, note)
                else:
                    for claim in group:
                        note = (
                            f"Corroborated across {indep_count} independent source(s) "
                            f"(variance {round(spread * 100, 1)}%)."
                        )
                        claim_status_notes[claim.id] = ("verified", indep_count, 0, note)

        assessments: list[ClaimConfidenceAssessment] = []
        for claim in claims:
            status, indep_count, contradictions, base_note = claim_status_notes[claim.id]
            evidences = [link.evidence for link in claim.evidence_links if link.evidence is not None]
            score, level, factor_note = self._score_claim(
                evidences=evidences,
                sources_by_id=sources_by_id,
                verification_status=status,
                independent_sources=indep_count,
                contradictions=contradictions,
            )

            claim.verification_status = status
            claim.confidence_score = score
            claim.independent_source_count = indep_count
            claim.contradiction_count = contradictions

            assessments.append(
                ClaimConfidenceAssessment(
                    claim_id=claim.id,
                    verification_status=status,
                    confidence_score=score,
                    confidence_level=level,
                    evidence_count=len(evidences),
                    independent_sources=indep_count,
                    contradictions=contradictions,
                    reasoning=f"{base_note} {factor_note}".strip(),
                )
            )

        overall = round(sum(a.confidence_score for a in assessments) / len(assessments), 2)
        return ConfidenceEvaluationSummary(
            overall_confidence=overall,
            total_claims=len(claims),
            verified_claims=sum(1 for c in claims if c.verification_status == "verified"),
            conflicting_claims=sum(1 for c in claims if c.verification_status == "conflicting"),
            unsupported_claims=sum(1 for c in claims if c.verification_status == "unsupported"),
            context_differences=context_differences,
            assessments=assessments,
        )

    def _count_independent_sources(
        self,
        group: list[ClaimModel],
        sources_by_id: dict[str, SourceModel],
    ) -> tuple[int, int]:
        """Count truly independent sources, collapsing same-domain or near-identical text echoes."""
        evidences: list[EvidenceModel] = [
            link.evidence for claim in group for link in claim.evidence_links if link.evidence is not None
        ]
        if not evidences:
            return 0, 0

        distinct_origins: list[tuple[str, set[str]]] = []
        for ev in evidences:
            src = sources_by_id.get(ev.source_id)
            origin_key = (src.publisher or src.domain).lower() if src else ev.source_id
            tokens = set(re.findall(r"[a-z0-9]{4,}", ev.excerpt.lower()))

            is_echo = False
            for seen_origin, seen_tokens in distinct_origins:
                if origin_key == seen_origin:
                    is_echo = True
                    break
                if tokens and seen_tokens:
                    jaccard = len(tokens & seen_tokens) / max(len(tokens | seen_tokens), 1)
                    if jaccard >= 0.80:
                        is_echo = True
                        break
            if not is_echo:
                distinct_origins.append((origin_key, tokens))

        return len(distinct_origins), len(evidences)

    def _score_claim(
        self,
        *,
        evidences: list[EvidenceModel],
        sources_by_id: dict[str, SourceModel],
        verification_status: str,
        independent_sources: int,
        contradictions: int,
    ) -> tuple[float, str, str]:
        if not evidences:
            return 0.2, "low", "No linked evidence records."

        credibility_vals: list[float] = []
        recency_vals: list[float] = []
        relevance_vals: list[float] = []
        any_mock = False

        now = datetime.now(timezone.utc)
        for ev in evidences:
            src = sources_by_id.get(ev.source_id)
            if src is not None:
                credibility_vals.append(src.credibility_score)
                if src.is_mock:
                    any_mock = True
            else:
                credibility_vals.append(0.5)

            relevance_vals.append(ev.relevance_score)
            if ev.published_at is not None:
                dt = ev.published_at if ev.published_at.tzinfo else ev.published_at.replace(tzinfo=timezone.utc)
                age_days = (now - dt).days
                recency_vals.append(1.0 if age_days <= 365 else 0.7 if age_days <= 1095 else 0.4)
            else:
                recency_vals.append(0.45)

        avg_cred = sum(credibility_vals) / len(credibility_vals)
        avg_recency = sum(recency_vals) / len(recency_vals)
        avg_rel = sum(relevance_vals) / len(relevance_vals)
        breadth_score = min(1.0, independent_sources / 3.0)

        raw_score = (avg_cred * 0.35) + (avg_recency * 0.20) + (avg_rel * 0.20) + (breadth_score * 0.25)
        if verification_status == "verified":
            raw_score += 0.12
        elif verification_status == "conflicting":
            raw_score -= min(0.25, 0.12 + 0.05 * contradictions)
        elif verification_status == "unsupported":
            raw_score -= 0.08

        if any_mock:
            raw_score = min(raw_score, 0.45)
            factor_note = "Mock source cap applied (0.45 max) because live API evidence is absent."
        else:
            factor_note = (
                f"Credibility {round(avg_cred, 2)}, recency {round(avg_recency, 2)}, "
                f"relevance {round(avg_rel, 2)}."
            )

        score = round(max(0.05, min(0.99, raw_score)), 2)
        level = "high" if score >= 0.75 else "medium" if score >= 0.50 else "low"
        return score, level, factor_note

