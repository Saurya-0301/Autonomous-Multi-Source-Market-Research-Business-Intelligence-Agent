"""Trend lifecycle discovery from Market Signals and Knowledge Graph entities."""

from collections import defaultdict
from pydantic import BaseModel, Field

from app.models.knowledge import EvidenceModel, MarketSignalModel


class DiscoveredTrendData(BaseModel):
    name: str
    description: str
    stage: str  # emerging, accelerating, mature, declining
    mention_frequency: int
    growth_rate: float | None
    source_diversity: int
    evidence_strength: float
    supporting_evidence_ids: list[str] = Field(default_factory=list)


class TrendAnalyzer:
    """Classifies market trends by frequency, sentiment momentum, source diversity, and strength."""

    def analyze(
        self,
        *,
        signals: list[MarketSignalModel],
        evidences: list[EvidenceModel],
    ) -> list[DiscoveredTrendData]:
        if not signals:
            return []

        ev_by_doc: dict[str, list[EvidenceModel]] = defaultdict(list)
        for ev in evidences:
            ev_by_doc[ev.source_document_id].append(ev)

        grouped: dict[str, list[MarketSignalModel]] = defaultdict(list)
        for sig in signals:
            grouped[sig.topic].append(sig)

        trends: list[DiscoveredTrendData] = []
        for topic, items in grouped.items():
            freq = len(items)
            doc_ids = {s.source_document_id for s in items}
            linked_evs = [ev for doc_id in doc_ids for ev in ev_by_doc.get(doc_id, [])]
            unique_sources = len({ev.source_id for ev in linked_evs}) or 1
            mean_strength = round(sum(s.signal_strength for s in items) / freq, 2)

            pos = sum(1 for s in items if s.sentiment == "positive")
            neg = sum(1 for s in items if s.sentiment == "negative")

            if neg > pos and neg >= 2:
                stage = "declining"
            elif freq >= 2 and pos >= neg and mean_strength >= 0.72:
                stage = "accelerating"
            elif unique_sources >= 3 and pos == neg:
                stage = "mature"
            else:
                stage = "emerging"

            trends.append(
                DiscoveredTrendData(
                    name=topic.replace("_", " ").title(),
                    description=items[0].summary[:500],
                    stage=stage,
                    mention_frequency=freq,
                    growth_rate=None,
                    source_diversity=unique_sources,
                    evidence_strength=mean_strength,
                    supporting_evidence_ids=[ev.id for ev in linked_evs[:10]],
                )
            )

        trends.sort(key=lambda item: (item.evidence_strength, item.mention_frequency), reverse=True)
        return trends

