"""Domain-independent Entity, Claim, Topic, and Market Signal extraction."""

import re
from pydantic import BaseModel, Field

_NUMERIC_CLAIM_PATTERN = re.compile(
    r"(?P<value>\d[\d,]*(?:\.\d+)?)\s*"
    r"(?P<unit>%|percent|trillion|billion|million|crore|lakh|units|vehicles|users|customers|gw|mw|bps)"
    r"(?=\s|$|[.,;:)])",
    re.IGNORECASE,
)
_PERIOD_PATTERN = re.compile(r"\b(?:FY\s?20\d{2}(?:[-/]\d{2})?|Q[1-4]\s?20\d{2}|20\d{2}(?:[-–]\d{2,4})?)\b", re.IGNORECASE)
_ORG_SUFFIX_PATTERN = re.compile(
    r"\b([A-Z][A-Za-z0-9&.-]+(?:\s+[A-Z][A-Za-z0-9&.-]+){0,3}\s+"
    r"(?:Inc\.?|Corp\.?|Ltd\.?|LLC|Technologies|Motors|Systems|Labs|Energy|Ventures|Capital|Partners|Group|Authority|Consortium))\b"
)

_TECHNOLOGY_TERMS: tuple[str, ...] = (
    "Artificial Intelligence",
    "Generative AI",
    "Machine Learning",
    "LLM",
    "Cloud Computing",
    "5G",
    "Solid-State Battery",
    "LFP Battery",
    "Solar PV",
    "Green Hydrogen",
    "Edge Computing",
    "Blockchain",
    "API",
    "Robotics",
    "Autonomous Driving",
    "Telemedicine",
    "Semiconductor",
)

_POLICY_KEYWORDS: tuple[tuple[str, str], ...] = (
    ("compliance", "Regulatory Compliance Standards"),
    ("subsid", "Government Subsidy & Incentive Program"),
    ("tariff", "Trade & Tariff Policy"),
    ("regulation", "Sector Regulatory Framework"),
    ("policy", "Public Sector Policy Framework"),
    ("tax credit", "Tax Credit & Fiscal Incentive"),
    ("gdpr", "Data Privacy Regulation (GDPR)"),
    ("pli", "Production Linked Incentive (PLI)"),
)


class ExtractedEntityData(BaseModel):
    canonical_name: str
    entity_type: str  # company, product, technology, policy, investor, market, segment
    attributes: dict[str, object] = Field(default_factory=dict)


class ExtractedRelationData(BaseModel):
    source_name: str
    source_type: str
    target_name: str
    target_type: str
    relation_type: str
    confidence: float = 0.75


class ExtractedClaimData(BaseModel):
    metric_key: str
    claim_text: str
    numeric_value: float | None
    unit: str | None
    period: str | None
    scope_definition: str
    claim_kind: str  # fact, estimate, prediction


class ExtractedSignalData(BaseModel):
    signal_type: str
    topic: str
    summary: str
    sentiment: str
    signal_strength: float


class DocumentKnowledgeExtraction(BaseModel):
    topics: list[str]
    entities: list[ExtractedEntityData]
    relations: list[ExtractedRelationData]
    claims: list[ExtractedClaimData]
    signals: list[ExtractedSignalData]


def extract_document_knowledge(
    *,
    cleaned_text: str,
    title: str,
    industry: str,
    geography: str,
    target_competitors: list[str],
    source_type: str,
) -> DocumentKnowledgeExtraction:
    """Extract entities, relationships, numeric claims, topics, and signals from cleaned text."""
    market_name = f"{industry.replace('_', ' ').title()} ({geography})"
    entities: list[ExtractedEntityData] = [
        ExtractedEntityData(
            canonical_name=market_name,
            entity_type="market",
            attributes={"industry": industry, "geography": geography},
        )
    ]
    relations: list[ExtractedRelationData] = []
    seen_entities: set[tuple[str, str]] = {(market_name, "market")}

    def add_entity(name: str, etype: str, attrs: dict[str, object] | None = None) -> None:
        key = (name, etype)
        if key not in seen_entities:
            seen_entities.add(key)
            entities.append(
                ExtractedEntityData(canonical_name=name, entity_type=etype, attributes=attrs or {})
            )

    combined = f"{title}. {cleaned_text}"
    lowered = combined.lower()

    # 1. Companies (explicit target competitors + organization suffix patterns)
    company_names: list[str] = []
    for competitor in target_competitors:
        if competitor.lower() in lowered:
            add_entity(competitor, "company", {"tracked_competitor": True})
            company_names.append(competitor)
            relations.append(
                ExtractedRelationData(
                    source_name=competitor,
                    source_type="company",
                    target_name=market_name,
                    target_type="market",
                    relation_type="OPERATES_IN",
                    confidence=0.88,
                )
            )

    for match in _ORG_SUFFIX_PATTERN.finditer(combined):
        org_name = match.group(1).strip()
        if len(org_name) < 4:
            continue
        is_investor = any(tok in org_name for tok in ("Ventures", "Capital", "Partners"))
        etype = "investor" if is_investor else "company"
        add_entity(org_name, etype)
        if etype == "company":
            company_names.append(org_name)
            relations.append(
                ExtractedRelationData(
                    source_name=org_name,
                    source_type="company",
                    target_name=market_name,
                    target_type="market",
                    relation_type="OPERATES_IN",
                    confidence=0.72,
                )
            )
        elif company_names:
            relations.append(
                ExtractedRelationData(
                    source_name=org_name,
                    source_type="investor",
                    target_name=company_names[0],
                    target_type="company",
                    relation_type="INVESTED_IN",
                    confidence=0.68,
                )
            )

    # Link co-occurring competitors
    unique_companies = list(dict.fromkeys(company_names))
    if len(unique_companies) >= 2:
        primary = unique_companies[0]
        for peer in unique_companies[1:4]:
            relations.append(
                ExtractedRelationData(
                    source_name=primary,
                    source_type="company",
                    target_name=peer,
                    target_type="company",
                    relation_type="COMPETES_WITH",
                    confidence=0.75,
                )
            )

    # 2. Technologies (word-boundary matched to avoid substring false positives like Capital->API)
    for tech in _TECHNOLOGY_TERMS:
        if re.search(rf"\b{re.escape(tech.lower())}\b", lowered):
            add_entity(tech, "technology")
            relations.append(
                ExtractedRelationData(
                    source_name=tech,
                    source_type="technology",
                    target_name=market_name,
                    target_type="market",
                    relation_type="ENABLES",
                    confidence=0.76,
                )
            )

    # 3. Policies & Regulatory Frameworks
    for keyword, policy_label in _POLICY_KEYWORDS:
        if re.search(rf"\b{re.escape(keyword)}", lowered):
            add_entity(policy_label, "policy")
            relations.append(
                ExtractedRelationData(
                    source_name=policy_label,
                    source_type="policy",
                    target_name=market_name,
                    target_type="market",
                    relation_type="AFFECTS",
                    confidence=0.80,
                )
            )

    # 4. Topics & Market Signals
    topics = _classify_topics(lowered, source_type)
    signals = _detect_signals(cleaned_text=cleaned_text, title=title, topics=topics)

    # 5. Numeric Claims
    claims = _extract_claims(cleaned_text)

    return DocumentKnowledgeExtraction(
        topics=topics,
        entities=entities,
        relations=relations,
        claims=claims,
        signals=signals,
    )


def _classify_topics(lowered: str, source_type: str) -> list[str]:
    topics: list[str] = []
    checks = [
        ("market_sizing", ("market size", "tam", "sam", "revenue", "valuation", "billion", "million", "crore")),
        ("growth_trajectory", ("cagr", "growth", "grew", "expanded", "forecast", "trajectory")),
        ("competition", ("competitor", "market share", "incumbent", "entrant", "pricing", "rivalry")),
        ("regulation", ("policy", "regulation", "compliance", "subsidy", "tariff", "ministry", "government")),
        ("technology", ("technology", "ai", "automation", "infrastructure", "battery", "cloud", "platform")),
        ("investment", ("funding", "investment", "venture", "capital", "acquisition", "ipo")),
        ("customer_demand", ("adoption", "demand", "customer", "enterprise", "consumer", "willingness")),
        ("risk", ("risk", "constraint", "bottleneck", "headwind", "shortage", "uncertainty")),
    ]
    for topic, words in checks:
        if any(word in lowered for word in words):
            topics.append(topic)
    if not topics:
        topics.append("regulation" if source_type == "government_publication" else "market_overview")
    return topics


def _detect_signals(*, cleaned_text: str, title: str, topics: list[str]) -> list[ExtractedSignalData]:
    lowered = f"{title} {cleaned_text}".lower()
    signals: list[ExtractedSignalData] = []
    sentence = _sentences(cleaned_text)[0] if _sentences(cleaned_text) else title

    positive_words = ("growth", "expanded", "surge", "adoption", "incentive", "opportunity", "reducing entry friction")
    negative_words = ("risk", "decline", "shortage", "headwind", "delay", "penalty", "contraction")
    pos_hits = sum(1 for w in positive_words if w in lowered)
    neg_hits = sum(1 for w in negative_words if w in lowered)
    sentiment = "positive" if pos_hits > neg_hits else "negative" if neg_hits > pos_hits else "neutral"

    signal_map = {
        "growth_trajectory": ("growth_acceleration", 0.78),
        "regulation": ("regulatory_shift", 0.82),
        "competition": ("competitive_move", 0.74),
        "investment": ("funding_activity", 0.72),
        "technology": ("technology_shift", 0.75),
        "risk": ("risk_alert", 0.77),
        "customer_demand": ("demand_inflection", 0.76),
    }

    for topic in topics[:3]:
        sig_type, base_strength = signal_map.get(topic, ("market_activity", 0.65))
        signals.append(
            ExtractedSignalData(
                signal_type=sig_type,
                topic=topic,
                summary=sentence[:500],
                sentiment=sentiment,
                signal_strength=round(min(1.0, base_strength + 0.05 * min(pos_hits + neg_hits, 3)), 2),
            )
        )
    return signals


def _extract_claims(cleaned_text: str) -> list[ExtractedClaimData]:
    claims: list[ExtractedClaimData] = []
    for sentence in _sentences(cleaned_text):
        clauses = re.split(r"(?:,\s+|;\s+|\s+with\s+|\s+while\s+)", sentence)
        full_lowered = sentence.lower()
        for clause in clauses:
            for match in _NUMERIC_CLAIM_PATTERN.finditer(clause):
                raw_unit = match.group("unit").lower()
                unit = "%" if raw_unit in {"%", "percent"} else raw_unit
                numeric_val = float(match.group("value").replace(",", ""))
                clause_lowered = clause.lower()

                if any(w in clause_lowered for w in ("projected", "forecast", "expected", "cagr", "through 20", "by 20")):
                    claim_kind = "prediction"
                elif any(w in clause_lowered for w in ("estimated", "estimate", "approx", "around", "roughly")):
                    claim_kind = "estimate"
                else:
                    claim_kind = "fact"

                claims.append(
                    ExtractedClaimData(
                        metric_key=_classify_metric(clause_lowered),
                        claim_text=sentence[:1500],
                        numeric_value=numeric_val,
                        unit=unit,
                        period=_extract_period(clause) or _extract_period(sentence),
                        scope_definition=_classify_scope(full_lowered),
                        claim_kind=claim_kind,
                    )
                )
    return claims


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def _classify_metric(lowered: str) -> str:
    if "cagr" in lowered:
        return "cagr"
    if "market share" in lowered or "share" in lowered:
        return "market_share"
    if "market size" in lowered or "revenue" in lowered or "valuation" in lowered or "tam" in lowered:
        return "market_size"
    if "growth" in lowered or "grew" in lowered or "expanded" in lowered or "%" in lowered:
        return "growth_rate"
    if "investment" in lowered or "funding" in lowered:
        return "capital_investment"
    return "market_statistic"


def _extract_period(text: str) -> str | None:
    match = _PERIOD_PATTERN.search(text)
    return match.group(0).upper().replace(" ", "") if match else None


def _classify_scope(lowered: str) -> str:
    if "fy" in lowered or "financial year" in lowered or "fiscal" in lowered:
        return "financial_year"
    if "enterprise" in lowered or "b2b" in lowered:
        return "enterprise_segment"
    if "consumer" in lowered or "retail" in lowered:
        return "consumer_segment"
    if "global" in lowered or "worldwide" in lowered:
        return "global_scope"
    return "general_scope"
