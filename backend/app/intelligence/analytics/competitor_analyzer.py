"""Competitive intelligence synthesis from Knowledge Graph entities and Evidence."""

import re

from pydantic import BaseModel, Field

from app.models.knowledge import EntityModel, EntityRelationshipModel, EvidenceModel


class CompetitorProfileData(BaseModel):
    entity_id: str | None
    name: str
    positioning: str
    pricing_summary: str
    funding_summary: str
    market_presence_score: float
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    products: list[str] = Field(default_factory=list)
    supporting_evidence_ids: list[str] = Field(default_factory=list)


class CompetitorAnalyzer:
    """Builds structured competitor comparison profiles strictly from observed entities & evidence."""

    def analyze(
        self,
        *,
        entities: list[EntityModel],
        relationships: list[EntityRelationshipModel],
        evidences: list[EvidenceModel],
        target_competitors: list[str],
    ) -> list[CompetitorProfileData]:
        company_entities = [e for e in entities if e.entity_type == "company"]
        company_by_lower = {e.canonical_name.lower(): e for e in company_entities}

        # Include explicit target competitors even if sparsely mentioned yet
        names_to_profile = list(
            dict.fromkeys(
                [e.canonical_name for e in company_entities] + [c for c in target_competitors if c.strip()]
            )
        )
        if not names_to_profile:
            return []

        profiles: list[CompetitorProfileData] = []
        for name in names_to_profile:
            entity = company_by_lower.get(name.lower())
            lowered_name = name.lower()
            matching_evs = [ev for ev in evidences if lowered_name in ev.excerpt.lower()]
            ev_ids = [ev.id for ev in matching_evs]

            degree = 0
            if entity is not None:
                degree = sum(
                    1
                    for rel in relationships
                    if rel.source_entity_id == entity.id or rel.target_entity_id == entity.id
                )

            mentions = entity.mention_count if entity is not None else len(matching_evs)
            presence = round(min(0.95, 0.25 + (mentions * 0.15) + (degree * 0.10)), 2)

            combined_text = " ".join(ev.excerpt for ev in matching_evs)
            pricing = _extract_phrase(combined_text, r"([^.]*\b(?:pricing|price|cost|subscription|margin)\b[^.]*\.)")
            funding = _extract_phrase(combined_text, r"([^.]*\b(?:funding|raised|valuation|invested|capital)\b[^.]*\.)")

            strengths: list[str] = []
            weaknesses: list[str] = []
            if mentions >= 2:
                strengths.append(f"High signal visibility ({mentions} mentions across collected sources)")
            if degree >= 2:
                strengths.append("Established market & competitive graph connections")
            if not matching_evs:
                weaknesses.append("Insufficient direct source evidence; targeted competitor research recommended")
            elif "risk" in combined_text.lower() or "challenge" in combined_text.lower():
                weaknesses.append("Operational or competitive headwinds noted in source excerpts")

            positioning = (
                matching_evs[0].excerpt[:280]
                if matching_evs
                else f"Tracked competitor '{name}' with no dedicated source excerpts acquired yet."
            )

            profiles.append(
                CompetitorProfileData(
                    entity_id=entity.id if entity else None,
                    name=name,
                    positioning=positioning,
                    pricing_summary=pricing or "Unavailable in collected sources",
                    funding_summary=funding or "Unavailable in collected sources",
                    market_presence_score=presence,
                    strengths=strengths or ["Identified market participant"],
                    weaknesses=weaknesses or ["No explicit weaknesses captured in current evidence"],
                    products=[],
                    supporting_evidence_ids=ev_ids[:10],
                )
            )

        profiles.sort(key=lambda item: item.market_presence_score, reverse=True)
        return profiles


def _extract_phrase(text: str, pattern: str) -> str | None:
    if not text:
        return None
    match = re.search(pattern, text, re.IGNORECASE)
    return match.group(1).strip()[:250] if match else None

