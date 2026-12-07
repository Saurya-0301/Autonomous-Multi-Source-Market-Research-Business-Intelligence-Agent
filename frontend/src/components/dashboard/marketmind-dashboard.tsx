"use client";

import { FormEvent, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { isClickableExternalUrl } from "@/lib/url";
import { askSessionFollowUp } from "@/services/research-api";
import type {
  DashboardOverviewResponse,
  KnowledgeGraphSnapshot,
  SessionAnalyticsResponse,
  SessionClaimsResponse,
  SessionCompetitorsResponse,
  SessionFollowUpResponse,
  SessionOpportunitiesResponse,
  SessionRecommendationsResponse,
  SessionReportsResponse,
} from "@/types/research";

type Props = {
  sessionId: string;
  overview: DashboardOverviewResponse | null;
  analytics: SessionAnalyticsResponse | null;
  competitors: SessionCompetitorsResponse | null;
  opportunities: SessionOpportunitiesResponse | null;
  recommendations: SessionRecommendationsResponse | null;
  claims: SessionClaimsResponse | null;
  graph: KnowledgeGraphSnapshot | null;
  reports: SessionReportsResponse | null;
  runningPipeline: boolean;
  exportingFormat: "docx" | "pdf" | null;
  onRunFullPipeline: () => Promise<void>;
  onExportReport: (format: "docx" | "pdf") => Promise<void>;
};

const TABS = [
  { id: "overview", label: "Dashboard Overview" },
  { id: "market", label: "Market & Trends" },
  { id: "competitors", label: "Competitors" },
  { id: "opportunities", label: "Opportunities & Risks" },
  { id: "evidence", label: "Evidence Explorer" },
  { id: "graph", label: "Knowledge Graph" },
  { id: "ask", label: "Follow-Up Q&A" },
  { id: "reports", label: "Reports & Export" },
] as const;

const REPORT_SECTIONS = [
  "1. Executive Summary",
  "2. Research Question",
  "3. Market Overview",
  "4. Market Size and Growth",
  "5. Market Trends",
  "6. Competitive Landscape",
  "7. Customer and Segment Analysis",
  "8. Technology Landscape",
  "9. Regulatory Environment",
  "10. Opportunities",
  "11. Risks",
  "12. Scenario Analysis",
  "13. Strategic Recommendations",
  "14. Confidence and Limitations",
  "15. Methodology",
  "16. Sources and References",
] as const;

type TabId = (typeof TABS)[number]["id"];

const PIE_COLORS = ["#6ee7b7", "#fda4af", "#fcd34d", "#67e8f9"];

export default function MarketMindDashboard({
  sessionId,
  overview,
  analytics,
  competitors,
  opportunities,
  recommendations,
  claims,
  graph,
  reports,
  runningPipeline,
  exportingFormat,
  onRunFullPipeline,
  onExportReport,
}: Props) {
  const [activeTab, setActiveTab] = useState<TabId>("overview");
  const [claimFilter, setClaimFilter] = useState<string>("all");
  const [entityFilter, setEntityFilter] = useState<string>("all");
  const [question, setQuestion] = useState(
    "What are the primary market opportunities, risks, and recommended entry strategies?"
  );
  const [followUp, setFollowUp] = useState<SessionFollowUpResponse | null>(null);
  const [asking, setAsking] = useState(false);

  async function handleAsk(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!question.trim()) return;
    setAsking(true);
    try {
      const res = await askSessionFollowUp(sessionId, question.trim());
      setFollowUp(res);
    } finally {
      setAsking(false);
    }
  }

  if (!overview) return null;

  const filteredClaims =
    claims?.items.filter((c) => claimFilter === "all" || c.verification_status === claimFilter) ??
    [];
  const filteredNodes =
    graph?.nodes.filter((n) => entityFilter === "all" || n.entity_type === entityFilter) ?? [];

  return (
    <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-900/80 p-6">
      <div className="flex flex-col gap-4 border-b border-slate-800 pb-5 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold tracking-[0.2em] text-cyan-300 uppercase">
            Layer 12 · MarketMind Intelligence Command Center
          </p>
          <h3 className="mt-1 text-2xl font-bold text-slate-50">
            Executive Intelligence Dashboard
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            {overview.industry.replace(/_/g, " ").toUpperCase()} · {overview.geography} · Horizon{" "}
            {overview.time_horizon} · Decision: {overview.decision.replace(/_/g, " ")}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={exportingFormat !== null}
            onClick={() => void onExportReport("docx")}
            className="rounded-xl border border-cyan-400/40 bg-cyan-400/10 px-3.5 py-2.5 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-400/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {exportingFormat === "docx" ? "Exporting DOCX…" : "Export DOCX"}
          </button>
          <button
            type="button"
            disabled={exportingFormat !== null}
            onClick={() => void onExportReport("pdf")}
            className="rounded-xl border border-violet-400/40 bg-violet-400/10 px-3.5 py-2.5 text-xs font-semibold text-violet-200 transition hover:bg-violet-400/20 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {exportingFormat === "pdf" ? "Exporting PDF…" : "Export PDF"}
          </button>
          <button
            type="button"
            disabled={runningPipeline}
            onClick={() => void onRunFullPipeline()}
            className="rounded-xl bg-gradient-to-r from-cyan-300 to-emerald-300 px-5 py-2.5 text-xs font-bold text-slate-950 shadow-md transition hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {runningPipeline ? "Running Autonomous Pipeline…" : "⚡ Run Full Autonomous Pipeline"}
          </button>
        </div>
      </div>

      {/* 8 Top-level KPI Cards */}
      <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8">
        <KpiCard label="State" value={overview.state} accent="cyan" />
        <KpiCard
          label="Completion"
          value={`${Math.round(overview.completion_score * 100)}%`}
          accent="emerald"
        />
        <KpiCard
          label="Confidence"
          value={`${Math.round(overview.evidence_confidence * 100)}%`}
          accent="violet"
        />
        <KpiCard label="Sources" value={String(overview.sources_count)} accent="slate" />
        <KpiCard
          label="Verified Claims"
          value={`${overview.verified_claims_count}/${overview.total_claims_count}`}
          accent="emerald"
        />
        <KpiCard label="Insights" value={String(overview.insights_count)} accent="cyan" />
        <KpiCard
          label="Opportunities"
          value={String(overview.opportunities_count)}
          accent="amber"
        />
        <KpiCard
          label="KG Entities"
          value={`${overview.graph_nodes_count}N/${overview.graph_edges_count}E`}
          accent="violet"
        />
      </div>

      {/* Sub-navigation Tabs */}
      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-800 pb-4">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-xl border px-3.5 py-2 text-xs font-semibold transition ${
              activeTab === tab.id
                ? "border-cyan-400 bg-cyan-400/15 text-cyan-200"
                : "border-slate-800 bg-slate-950 text-slate-400 hover:border-slate-700 hover:text-slate-200"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview Charts */}
      {activeTab === "overview" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <h4 className="text-sm font-semibold text-slate-100">
              Claim Verification Distribution
            </h4>
            <p className="text-xs text-slate-400">
              Corroborated vs conflicting vs single-source claims
            </p>
            <div className="mt-3 h-64">
              <ResponsiveContainer height="100%" width="100%">
                <PieChart>
                  <Pie
                    data={overview.claim_status_distribution}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={50}
                    outerRadius={82}
                    paddingAngle={3}
                  >
                    {overview.claim_status_distribution.map((entry, idx) => (
                      <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: "#020617",
                      border: "1px solid #334155",
                      borderRadius: "8px",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <h4 className="text-sm font-semibold text-slate-100">
              Opportunity Score Factor Breakdown
            </h4>
            <p className="text-xs text-slate-400">
              Multi-factor attractiveness dimensions (0–100 scale)
            </p>
            <div className="mt-3 h-64">
              {overview.opportunity_factor_series.length > 0 ? (
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart
                    data={overview.opportunity_factor_series}
                    layout="vertical"
                    margin={{ top: 4, right: 16, bottom: 4, left: 16 }}
                  >
                    <CartesianGrid horizontal={false} stroke="#1e293b" />
                    <XAxis domain={[0, 100]} stroke="#94a3b8" tick={{ fontSize: 11 }} type="number" />
                    <YAxis
                      dataKey="name"
                      stroke="#94a3b8"
                      tick={{ fontSize: 11 }}
                      type="category"
                      width={110}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#020617",
                        border: "1px solid #334155",
                        borderRadius: "8px",
                      }}
                    />
                    <Bar dataKey="value" fill="#34d399" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <p className="mt-20 text-center text-xs text-slate-500">
                  Run pipeline or strategic synthesis to populate opportunity factors.
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Market & Trends */}
      {activeTab === "market" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <h4 className="text-sm font-semibold text-slate-100">Trend Radar Distribution</h4>
            <div className="mt-3 h-60">
              <ResponsiveContainer height="100%" width="100%">
                <BarChart data={overview.trend_stage_distribution}>
                  <CartesianGrid stroke="#1e293b" vertical={false} />
                  <XAxis dataKey="name" stroke="#94a3b8" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} stroke="#94a3b8" tick={{ fontSize: 11 }} />
                  <Tooltip
                    contentStyle={{
                      background: "#020617",
                      border: "1px solid #334155",
                      borderRadius: "8px",
                    }}
                  />
                  <Bar dataKey="value" fill="#67e8f9" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <h4 className="text-sm font-semibold text-slate-100">
              Market Sizing, CAGR & Segments
            </h4>
            <div className="mt-3 max-h-60 space-y-2 overflow-y-auto pr-1 text-xs">
              {analytics?.metrics.map((m) => (
                <div
                  key={m.id}
                  className="flex items-center justify-between rounded-lg border border-slate-800 p-2.5"
                >
                  <div>
                    <span className="font-semibold text-slate-100">
                      {m.metric_name} ({m.period})
                    </span>
                    <span className="ml-2 text-[11px] text-slate-400">
                      {m.is_estimated ? "Estimated" : "Sourced"}
                    </span>
                  </div>
                  <span className="font-bold text-cyan-200">
                    {m.value} {m.unit}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 3: Competitors */}
      {activeTab === "competitors" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_1.4fr]">
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <h4 className="text-sm font-semibold text-slate-100">Market Presence Benchmark (%)</h4>
            <div className="mt-3 h-64">
              {overview.competitor_presence_series.length > 0 ? (
                <ResponsiveContainer height="100%" width="100%">
                  <BarChart data={overview.competitor_presence_series} layout="vertical">
                    <CartesianGrid horizontal={false} stroke="#1e293b" />
                    <XAxis domain={[0, 100]} stroke="#94a3b8" tick={{ fontSize: 11 }} type="number" />
                    <YAxis
                      dataKey="name"
                      stroke="#94a3b8"
                      tick={{ fontSize: 11 }}
                      type="category"
                      width={100}
                    />
                    <Tooltip
                      contentStyle={{
                        background: "#020617",
                        border: "1px solid #334155",
                        borderRadius: "8px",
                      }}
                    />
                    <Bar dataKey="value" fill="#a78bfa" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <p className="mt-20 text-center text-xs text-slate-500">
                  No competitors profiled yet.
                </p>
              )}
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {competitors?.items.map((comp) => (
              <div
                key={comp.id}
                className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-slate-100">{comp.name}</span>
                  <span className="rounded bg-violet-400/15 px-2 py-0.5 text-violet-200">
                    {Math.round(comp.market_presence_score * 100)}% presence
                  </span>
                </div>
                <p className="mt-2 text-slate-300">{comp.positioning}</p>
                <p className="mt-2 text-[11px] text-emerald-200">
                  <strong>Strengths:</strong> {comp.strengths.join("; ")}
                </p>
                <p className="mt-1 text-[11px] text-rose-200">
                  <strong>Weaknesses:</strong> {comp.weaknesses.join("; ")}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 4: Opportunities & Risks */}
      {activeTab === "opportunities" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-2">
          <div className="space-y-3">
            <h4 className="text-sm font-semibold text-slate-100">
              Scored Market Opportunities & Strategic Recommendations
            </h4>
            {opportunities?.opportunities.map((opp) => (
              <div
                key={opp.id}
                className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs"
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-100">{opp.title}</span>
                  <span className="rounded bg-emerald-400/15 px-2.5 py-0.5 font-bold text-emerald-200">
                    {Math.round(opp.overall_score * 100)} / 100
                  </span>
                </div>
                <p className="mt-1.5 text-slate-300">{opp.description}</p>
              </div>
            ))}
            {recommendations?.recommendations.map((rec) => (
              <div
                key={rec.id}
                className="rounded-xl border border-cyan-400/25 bg-slate-950 p-4 text-xs"
              >
                <span className="font-semibold text-cyan-300">
                  Recommendation P{rec.priority}: {rec.title}
                </span>
                <p className="mt-1 text-slate-200">{rec.recommended_strategy}</p>
              </div>
            ))}
          </div>

          <div className="space-y-3">
            <h4 className="text-sm font-semibold text-slate-100">Risk & Scenario Matrix</h4>
            {opportunities?.risks.map((r) => (
              <div
                key={r.id}
                className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs"
              >
                <span className="font-semibold text-rose-200">
                  [{r.category.toUpperCase()} · {r.severity}] {r.title}
                </span>
                <p className="mt-1 text-slate-300">{r.description}</p>
                <p className="mt-1 text-[11px] text-emerald-200">Mitigation: {r.mitigation}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 5: Evidence Explorer */}
      {activeTab === "evidence" && (
        <div className="mt-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-sm font-semibold text-slate-100">
              Evidence & Claim Verification Explorer
            </h4>
            <div className="flex gap-1.5 text-xs">
              {["all", "verified", "conflicting", "unsupported"].map((st) => (
                <button
                  key={st}
                  type="button"
                  onClick={() => setClaimFilter(st)}
                  className={`rounded-lg border px-2.5 py-1 capitalize ${
                    claimFilter === st
                      ? "border-cyan-400 bg-cyan-400/15 text-cyan-200"
                      : "border-slate-800 bg-slate-950 text-slate-400"
                  }`}
                >
                  {st}
                </button>
              ))}
            </div>
          </div>

          <div className="max-h-96 space-y-2.5 overflow-y-auto pr-1 text-xs">
            {filteredClaims.map((claim) => (
              <div
                key={claim.id}
                className="rounded-xl border border-slate-800 bg-slate-950 p-3.5"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-semibold text-cyan-300">
                    {claim.metric_key} · {claim.claim_kind.toUpperCase()}
                    {claim.numeric_value !== null ? ` (${claim.numeric_value} ${claim.unit ?? ""})` : ""}
                  </span>
                  <span className="rounded bg-slate-800 px-2.5 py-0.5 text-slate-200">
                    {claim.verification_status} · confidence {Math.round(claim.confidence_score * 100)}% ·{" "}
                    {claim.independent_source_count} independent source(s)
                  </span>
                </div>
                <p className="mt-1.5 text-slate-100">{claim.claim_text}</p>
                {claim.evidence.map((ev) => (
                  <p key={ev.evidence_id} className="mt-1 text-[11px] text-slate-400">
                    ↳ [{ev.is_mock ? "MOCK" : "LIVE"}] {ev.source_title} (
                    {isClickableExternalUrl(ev.source_url, ev.is_mock) ? (
                      <a
                        href={ev.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-cyan-300 underline-offset-2 hover:text-cyan-200 hover:underline"
                      >
                        {ev.source_url} ↗
                      </a>
                    ) : (
                      ev.source_url
                    )}
                    )
                  </p>
                ))}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 6: Knowledge Graph Explorer */}
      {activeTab === "graph" && (
        <div className="mt-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-sm font-semibold text-slate-100">
              Interactive Knowledge Graph Explorer
            </h4>
            <div className="flex flex-wrap gap-1.5 text-xs">
              {["all", "market", "company", "technology", "policy", "investor"].map((et) => (
                <button
                  key={et}
                  type="button"
                  onClick={() => setEntityFilter(et)}
                  className={`rounded-lg border px-2.5 py-1 capitalize ${
                    entityFilter === et
                      ? "border-violet-400 bg-violet-400/15 text-violet-200"
                      : "border-slate-800 bg-slate-950 text-slate-400"
                  }`}
                >
                  {et}
                </button>
              ))}
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
              <p className="text-xs font-semibold text-slate-300">
                Entities ({filteredNodes.length})
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                {filteredNodes.map((node) => (
                  <span
                    key={node.id}
                    className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-100"
                  >
                    <strong className="text-cyan-300">{node.entity_type}:</strong>{" "}
                    {node.canonical_name} ({node.mention_count}x)
                  </span>
                ))}
              </div>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
              <p className="text-xs font-semibold text-slate-300">
                Directed Relationships ({graph?.edges.length ?? 0})
              </p>
              <div className="mt-3 max-h-64 space-y-1.5 overflow-y-auto pr-1 text-xs">
                {graph?.edges.map((edge) => (
                  <div
                    key={edge.id}
                    className="rounded border border-slate-800 bg-slate-900/50 px-3 py-2 text-slate-200"
                  >
                    {edge.source_name}{" "}
                    <span className="font-semibold text-violet-300">
                      —[{edge.relation_type}]→
                    </span>{" "}
                    {edge.target_name}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Tab 7: Follow-Up Q&A */}
      {activeTab === "ask" && (
        <div className="mt-6 rounded-xl border border-slate-800 bg-slate-950 p-5">
          <h4 className="text-sm font-semibold text-slate-100">
            Session Follow-Up Intelligence Investigator
          </h4>
          <p className="mt-1 text-xs text-slate-400">
            Ask targeted follow-up questions answered strictly from this session&apos;s collected
            sources, extracted claims, and strategic insights.
          </p>

          <form className="mt-4 flex flex-col gap-2.5 sm:flex-row" onSubmit={handleAsk}>
            <input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="flex-1 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2.5 text-xs text-slate-100 outline-none focus:border-cyan-400"
              placeholder="Ask about market size, competitors, regulatory risks, or recommended entry strategy…"
            />
            <button
              type="submit"
              disabled={asking}
              className="rounded-xl bg-cyan-300 px-5 py-2.5 text-xs font-semibold text-slate-950 hover:bg-cyan-200 disabled:opacity-50"
            >
              {asking ? "Investigating…" : "Ask Session Memory"}
            </button>
          </form>

          {followUp && (
            <div className="mt-4 space-y-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-cyan-200">
                  Evidence-Grounded Response · Confidence {Math.round(followUp.confidence * 100)}%
                </span>
                {followUp.is_data_limited && (
                  <span className="rounded bg-amber-400/15 px-2 py-0.5 text-[11px] text-amber-200">
                    Mock / Limited Evidence
                  </span>
                )}
              </div>
              <p className="leading-relaxed text-slate-200">{followUp.answer}</p>
              {followUp.cited_sources.length > 0 && (
                <div>
                  <p className="font-semibold text-slate-300">Cited Session Sources:</p>
                  <ul className="mt-1 space-y-1 text-[11px] text-slate-400">
                    {followUp.cited_sources.map((src) => (
                      <li key={src.source_id}>
                        • [{src.is_mock ? "MOCK" : "LIVE"}] {src.title} (
                        {isClickableExternalUrl(src.url, src.is_mock) ? (
                          <a
                            href={src.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-cyan-300 underline-offset-2 hover:text-cyan-200 hover:underline"
                          >
                            {src.url} ↗
                          </a>
                        ) : (
                          src.url
                        )}
                        )
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Tab 8: Reports & Export */}
      {activeTab === "reports" && (
        <div className="mt-6 grid gap-6 lg:grid-cols-[1.1fr_1.4fr]">
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-5">
            <h4 className="text-sm font-semibold text-slate-100">
              16-Section Cited Intelligence Dossier
            </h4>
            <p className="mt-1 text-xs text-slate-400">
              Exports every analytical artifact with deterministic source references ([S1]–[Sn])
              and explicit epistemic labels ([FACT], [ESTIMATE], [PREDICTION], [AI INTERPRETATION],
              [ASSUMPTION]).
            </p>

            <div className="mt-4 flex flex-wrap gap-2.5">
              <button
                type="button"
                disabled={exportingFormat !== null}
                onClick={() => void onExportReport("docx")}
                className="rounded-xl bg-cyan-300 px-4 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {exportingFormat === "docx" ? "Generating DOCX…" : "Download DOCX Report"}
              </button>
              <button
                type="button"
                disabled={exportingFormat !== null}
                onClick={() => void onExportReport("pdf")}
                className="rounded-xl bg-violet-300 px-4 py-2.5 text-xs font-bold text-slate-950 transition hover:bg-violet-200 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {exportingFormat === "pdf" ? "Generating PDF…" : "Download PDF Report"}
              </button>
            </div>

            <div className="mt-5">
              <p className="text-xs font-semibold text-slate-300">Included Report Sections (16)</p>
              <ol className="mt-2 grid grid-cols-1 gap-1.5 text-[11px] text-slate-400 sm:grid-cols-2">
                {REPORT_SECTIONS.map((heading) => (
                  <li
                    key={heading}
                    className="rounded-lg border border-slate-800/80 bg-slate-900/60 px-2.5 py-1.5 text-slate-200"
                  >
                    {heading}
                  </li>
                ))}
              </ol>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950 p-5">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-semibold text-slate-100">Generated Report History</h4>
              <span className="rounded bg-slate-800 px-2.5 py-0.5 text-xs text-slate-300">
                {reports?.total ?? 0} exported
              </span>
            </div>

            {!reports || reports.items.length === 0 ? (
              <p className="mt-6 text-xs text-slate-500">
                No reports exported for this session yet. Use Download DOCX Report or Download PDF
                Report to generate and archive a cited dossier.
              </p>
            ) : (
              <div className="mt-4 max-h-80 space-y-2.5 overflow-y-auto pr-1 text-xs">
                {reports.items.map((rep) => (
                  <div
                    key={rep.id}
                    className="rounded-xl border border-slate-800 bg-slate-900/60 p-3.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-slate-100">{rep.title}</span>
                      <div className="flex items-center gap-1.5">
                        <span
                          className={`rounded px-2 py-0.5 text-[11px] font-bold uppercase ${
                            rep.format === "pdf"
                              ? "bg-violet-400/15 text-violet-200"
                              : "bg-cyan-400/15 text-cyan-200"
                          }`}
                        >
                          {rep.format}
                        </span>
                        {rep.is_data_limited && (
                          <span className="rounded bg-amber-400/15 px-2 py-0.5 text-[11px] text-amber-200">
                            Data Limited / Mock
                          </span>
                        )}
                      </div>
                    </div>
                    <p className="mt-1.5 text-[11px] text-slate-400">
                      {rep.section_count} sections · {rep.source_count} sources ·{" "}
                      {rep.evidence_count} evidence · confidence{" "}
                      {Math.round(rep.overall_confidence * 100)}% ·{" "}
                      {(rep.file_size_bytes / 1024).toFixed(1)} KB
                    </p>
                    <p className="mt-1 text-[10px] text-slate-500">
                      Report ID: {rep.id} · {new Date(rep.created_at).toLocaleString()}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function KpiCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: string;
  accent: "cyan" | "emerald" | "violet" | "amber" | "slate";
}) {
  const color = {
    cyan: "text-cyan-200",
    emerald: "text-emerald-200",
    violet: "text-violet-200",
    amber: "text-amber-200",
    slate: "text-slate-100",
  }[accent];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">
      <p className="text-[11px] text-slate-400">{label}</p>
      <p className={`mt-1 truncate text-sm font-bold ${color}`}>{value}</p>
    </div>
  );
}

