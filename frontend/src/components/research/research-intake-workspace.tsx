"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import MarketMindDashboard from "@/components/dashboard/marketmind-dashboard";
import AutonomousLoopPanel from "@/components/research/autonomous-loop-panel";
import IntelligenceAnalyticsPanel from "@/components/research/intelligence-analytics-panel";
import KnowledgeExplorerPanel from "@/components/research/knowledge-explorer-panel";
import StrategicDecisionPanel from "@/components/research/strategic-decision-panel";
import { isClickableExternalUrl } from "@/lib/url";
import {
  acquireResearchSignals,
  buildKnowledgeLayer,
  continueAutonomousResearch,
  createResearchSession,
  exportSessionReport,
  getDashboardOverview,
  getKnowledgeGraph,
  getResearchSession,
  getResearchSources,
  getResearchStatus,
  getSessionAnalytics,
  getSessionClaims,
  getSessionCompetitors,
  getSessionEvaluation,
  getSessionInsights,
  getSessionOpportunities,
  getSessionRecommendations,
  getSessionSignals,
  listResearchSessions,
  listSessionReports,
  recalculateIntelligence,
  synthesizeStrategicDecisions,
} from "@/services/research-api";
import type {
  DashboardOverviewResponse,
  KnowledgeGraphSnapshot,
  ResearchSessionDetail,
  ResearchSessionSummary,
  ResearchStatusDetail,
  SessionAnalyticsResponse,
  SessionClaimsResponse,
  SessionCompetitorsResponse,
  SessionEvaluationResponse,
  SessionInsightsResponse,
  SessionOpportunitiesResponse,
  SessionRecommendationsResponse,
  SessionReportsResponse,
  SessionSignalsResponse,
  SessionSourcesResponse,
} from "@/types/research";

const INDUSTRY_OPTIONS = [
  { value: "", label: "Auto-detect from query" },
  { value: "electric_vehicles", label: "Electric Vehicles" },
  { value: "artificial_intelligence", label: "Artificial Intelligence" },
  { value: "fintech", label: "FinTech" },
  { value: "healthcare", label: "Healthcare" },
  { value: "renewable_energy", label: "Renewable Energy" },
  { value: "saas", label: "SaaS & Cloud Software" },
  { value: "consumer_technology", label: "Consumer Technology" },
  { value: "manufacturing", label: "Manufacturing" },
  { value: "ecommerce", label: "E-Commerce" },
  { value: "telecommunications", label: "Telecommunications" },
];

const ALL_OBJECTIVES = [
  "market_size",
  "market_growth",
  "competitive_landscape",
  "customer_demand",
  "technology_trends",
  "regulatory_environment",
  "opportunities",
  "risks",
] as const;

export default function ResearchIntakeWorkspace() {
  const [query, setQuery] = useState(
    "Is the Indian EV market a good opportunity for a startup entering in 2027?"
  );
  const [industry, setIndustry] = useState("");
  const [geography, setGeography] = useState("");
  const [timeHorizon, setTimeHorizon] = useState("");
  const [competitorsInput, setCompetitorsInput] = useState("");
  const [selectedObjectives, setSelectedObjectives] = useState<string[]>([]);

  const [sessions, setSessions] = useState<ResearchSessionSummary[]>([]);
  const [activeSession, setActiveSession] = useState<ResearchSessionDetail | null>(null);
  const [activeStatus, setActiveStatus] = useState<ResearchStatusDetail | null>(null);
  const [sourcesData, setSourcesData] = useState<SessionSourcesResponse | null>(null);
  const [claimsData, setClaimsData] = useState<SessionClaimsResponse | null>(null);
  const [graphData, setGraphData] = useState<KnowledgeGraphSnapshot | null>(null);
  const [signalsData, setSignalsData] = useState<SessionSignalsResponse | null>(null);
  const [analyticsData, setAnalyticsData] = useState<SessionAnalyticsResponse | null>(null);
  const [competitorsData, setCompetitorsData] = useState<SessionCompetitorsResponse | null>(null);
  const [insightsData, setInsightsData] = useState<SessionInsightsResponse | null>(null);
  const [evaluationData, setEvaluationData] = useState<SessionEvaluationResponse | null>(null);
  const [opportunitiesData, setOpportunitiesData] = useState<SessionOpportunitiesResponse | null>(null);
  const [recommendationsData, setRecommendationsData] = useState<SessionRecommendationsResponse | null>(null);
  const [overviewData, setOverviewData] = useState<DashboardOverviewResponse | null>(null);
  const [reportsData, setReportsData] = useState<SessionReportsResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [acquiring, setAcquiring] = useState(false);
  const [buildingKnowledge, setBuildingKnowledge] = useState(false);
  const [calculating, setCalculating] = useState(false);
  const [continuing, setContinuing] = useState(false);
  const [synthesizing, setSynthesizing] = useState(false);
  const [runningPipeline, setRunningPipeline] = useState(false);
  const [exportingFormat, setExportingFormat] = useState<"docx" | "pdf" | null>(null);
  const [feedback, setFeedback] = useState<{ kind: "info" | "error"; text: string } | null>(null);

  const loadSession = useCallback(async (sessionId: string) => {
    setBusy(true);
    try {
      const [
        detail,
        statusDetail,
        sources,
        claims,
        graph,
        signals,
        analytics,
        competitors,
        insights,
        evaluation,
        opportunities,
        recommendations,
        overview,
        reports,
      ] = await Promise.all([
        getResearchSession(sessionId),
        getResearchStatus(sessionId),
        getResearchSources(sessionId),
        getSessionClaims(sessionId),
        getKnowledgeGraph(sessionId),
        getSessionSignals(sessionId),
        getSessionAnalytics(sessionId),
        getSessionCompetitors(sessionId),
        getSessionInsights(sessionId),
        getSessionEvaluation(sessionId),
        getSessionOpportunities(sessionId),
        getSessionRecommendations(sessionId),
        getDashboardOverview(sessionId),
        listSessionReports(sessionId),
      ]);
      setActiveSession(detail);
      setActiveStatus(statusDetail);
      setSourcesData(sources);
      setClaimsData(claims);
      setGraphData(graph);
      setSignalsData(signals);
      setAnalyticsData(analytics);
      setCompetitorsData(competitors);
      setInsightsData(insights);
      setEvaluationData(evaluation);
      setOpportunitiesData(opportunities);
      setRecommendationsData(recommendations);
      setOverviewData(overview);
      setReportsData(reports);
      setFeedback(null);
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Could not load research session.",
      });
    } finally {
      setBusy(false);
    }
  }, []);

  const refreshHistory = useCallback(
    async (autoLoadFirst = false) => {
      try {
        const list = await listResearchSessions();
        setSessions(list);
        if (autoLoadFirst && list[0]) {
          await loadSession(list[0].id);
        }
      } catch {
        // Backend may still be booting.
      }
    },
    [loadSession]
  );

  useEffect(() => {
    void refreshHistory(true);
  }, [refreshHistory]);

  function toggleObjective(objective: string) {
    setSelectedObjectives((prev) =>
      prev.includes(objective) ? prev.filter((item) => item !== objective) : [...prev, objective]
    );
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setFeedback(null);

    try {
      const competitors = competitorsInput
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);

      const created = await createResearchSession({
        query: query.trim(),
        industry: industry || undefined,
        geography: geography.trim() || undefined,
        time_horizon: timeHorizon.trim() || undefined,
        objectives: selectedObjectives.length > 0 ? selectedObjectives : undefined,
        competitors: competitors.length > 0 ? competitors : undefined,
      });
      setActiveSession(created);
      const [statusDetail, sources] = await Promise.all([
        getResearchStatus(created.id),
        getResearchSources(created.id),
      ]);
      setActiveStatus(statusDetail);
      setSourcesData(sources);
      setClaimsData(null);
      setGraphData(null);
      setSignalsData(null);
      setAnalyticsData(null);
      setCompetitorsData(null);
      setInsightsData(null);
      setEvaluationData(null);
      setOpportunitiesData(null);
      setRecommendationsData(null);
      setReportsData(null);
      const ov = await getDashboardOverview(created.id);
      setOverviewData(ov);
      await refreshHistory(false);
      setFeedback({
        kind: "info",
        text: `Specification & ${created.tasks.length} decision-aligned tasks generated (state: ${created.state}).`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Failed to initialize research session.",
      });
    } finally {
      setBusy(false);
    }
  }

  async function handleAcquireSignals() {
    if (!activeSession) return;
    setAcquiring(true);
    setFeedback(null);
    try {
      const result = await acquireResearchSignals(activeSession.id, 2);
      await loadSession(activeSession.id);
      await refreshHistory(false);
      setFeedback({
        kind: "info",
        text: `Acquired ${result.sources_saved} sources across ${result.tasks_attempted} task(s) (${result.duplicates_skipped} duplicates skipped, completion: ${Math.round(result.completion_score * 100)}%).`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Signal acquisition failed.",
      });
    } finally {
      setAcquiring(false);
    }
  }

  async function handleBuildKnowledge() {
    if (!activeSession) return;
    setBuildingKnowledge(true);
    setFeedback(null);
    try {
      const res = await buildKnowledgeLayer(activeSession.id);
      await loadSession(activeSession.id);
      setFeedback({
        kind: "info",
        text: `Knowledge Layer updated: ${res.claims_extracted} claims, ${res.entities_created} entities, ${res.relationships_created} edges, ${res.signals_detected} signals.`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Knowledge extraction failed.",
      });
    } finally {
      setBuildingKnowledge(false);
    }
  }

  async function handleRecalculate() {
    if (!activeSession) return;
    setCalculating(true);
    setFeedback(null);
    try {
      const res = await recalculateIntelligence(activeSession.id);
      await loadSession(activeSession.id);
      setFeedback({
        kind: "info",
        text: `Analyzed ${res.metrics_computed} metrics, ${res.trends_discovered} trends, ${res.competitors_profiled} competitors, and ${res.insights_discovered} insights (confidence ${Math.round(res.confidence_summary.overall_confidence * 100)}%).`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Quantitative analysis failed.",
      });
    } finally {
      setCalculating(false);
    }
  }

  async function handleContinueLoop() {
    if (!activeSession) return;
    setContinuing(true);
    setFeedback(null);
    try {
      const res = await continueAutonomousResearch(activeSession.id, 1, 2);
      await loadSession(activeSession.id);
      await refreshHistory(false);
      setFeedback({
        kind: "info",
        text: res.stopped
          ? `Loop stopped (${res.stop_reason ?? "complete"}) at Iteration ${res.current_iteration}.`
          : `Completed cycle in Iteration ${res.current_iteration} (${res.total_tasks} tasks, ${Math.round(res.completion_score * 100)}% complete).`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Autonomous loop failed.",
      });
    } finally {
      setContinuing(false);
    }
  }

  async function handleSynthesize() {
    if (!activeSession) return;
    setSynthesizing(true);
    setFeedback(null);
    try {
      const res = await synthesizeStrategicDecisions(activeSession.id);
      await loadSession(activeSession.id);
      await refreshHistory(false);
      setFeedback({
        kind: "info",
        text: `Synthesized ${res.opportunities_created} opportunities, ${res.risks_created} risks, ${res.recommendations_created} recommendations, and ${res.scenarios_created} scenarios (state: ${res.state}).`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Strategic synthesis failed.",
      });
    } finally {
      setSynthesizing(false);
    }
  }

  async function handleRunFullPipeline() {
    if (!activeSession) return;
    setRunningPipeline(true);
    setFeedback(null);
    try {
      await continueAutonomousResearch(activeSession.id, 1, 3);
      const synth = await synthesizeStrategicDecisions(activeSession.id);
      await loadSession(activeSession.id);
      await refreshHistory(false);
      setFeedback({
        kind: "info",
        text: `Autonomous pipeline complete (${synth.state}): ${synth.opportunities_created} opportunities, ${synth.risks_created} risks, ${synth.recommendations_created} recommendations.`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : "Full pipeline execution failed.",
      });
    } finally {
      setRunningPipeline(false);
    }
  }

  async function handleExportReport(format: "docx" | "pdf") {
    if (!activeSession) return;
    setExportingFormat(format);
    setFeedback(null);
    try {
      const exported = await exportSessionReport(activeSession.id, format);
      const [updatedReports, updatedSession] = await Promise.all([
        listSessionReports(activeSession.id),
        getResearchSession(activeSession.id),
      ]);
      setReportsData(updatedReports);
      setActiveSession(updatedSession);
      setFeedback({
        kind: "info",
        text: `Downloaded ${exported.filename} (${(exported.sizeBytes / 1024).toFixed(1)} KB, 16 cited sections).`,
      });
    } catch (error: unknown) {
      setFeedback({
        kind: "error",
        text: error instanceof Error ? error.message : `Failed to export ${format.toUpperCase()} report.`,
      });
    } finally {
      setExportingFormat(null);
    }
  }

  const spec = activeSession?.specification;
  const hasPendingTasks =
    activeSession?.tasks.some((t) => t.status === "pending" || t.status === "needs_research") ?? false;

  return (
    <section className="mt-8 space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 sm:p-8">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold tracking-[0.18em] text-cyan-300 uppercase">
              Layer 1 & 2 · Decision-First Research Intake
            </p>
            <h2 className="mt-1.5 text-2xl font-semibold text-slate-50">
              Initialize Autonomous Market Research
            </h2>
            <p className="mt-1.5 max-w-3xl text-sm text-slate-400">
              Convert any market question into a structured Research Specification, prioritized task
              queue, and execute multi-source signal acquisition.
            </p>
          </div>
          <span className="w-fit rounded-lg border border-cyan-400/30 bg-cyan-400/10 px-3 py-1.5 text-xs font-medium text-cyan-200">
            10-Phase Platform Active
          </span>
        </div>

        <form className="mt-6 space-y-5" onSubmit={handleSubmit}>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-300" htmlFor="mm-query">
              Market Research Question
            </label>
            <input
              id="mm-query"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-4 py-3 text-sm text-slate-100 outline-none placeholder:text-slate-600 focus:border-cyan-400"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              minLength={8}
              required
              placeholder="e.g. Should an enterprise SaaS startup enter the European FinTech compliance market in 2027?"
            />
          </div>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300" htmlFor="mm-industry">
                Industry (Optional)
              </label>
              <select
                id="mm-industry"
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 outline-none focus:border-cyan-400"
                value={industry}
                onChange={(event) => setIndustry(event.target.value)}
              >
                {INDUSTRY_OPTIONS.map((opt) => (
                  <option key={opt.value || "auto"} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300" htmlFor="mm-geography">
                Geography (Optional)
              </label>
              <input
                id="mm-geography"
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 outline-none placeholder:text-slate-600 focus:border-cyan-400"
                value={geography}
                onChange={(event) => setGeography(event.target.value)}
                placeholder="Auto-detect (e.g. India, Europe, Global)"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300" htmlFor="mm-horizon">
                Time Horizon (Optional)
              </label>
              <input
                id="mm-horizon"
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 outline-none placeholder:text-slate-600 focus:border-cyan-400"
                value={timeHorizon}
                onChange={(event) => setTimeHorizon(event.target.value)}
                placeholder="Auto-detect (e.g. 2027, 2026-2030)"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-300" htmlFor="mm-competitors">
                Competitors (Comma-separated)
              </label>
              <input
                id="mm-competitors"
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2.5 text-sm text-slate-100 outline-none placeholder:text-slate-600 focus:border-cyan-400"
                value={competitorsInput}
                onChange={(event) => setCompetitorsInput(event.target.value)}
                placeholder="e.g. Stripe, Adyen, Razorpay"
              />
            </div>
          </div>

          <div>
            <p className="mb-2 text-xs font-medium text-slate-300">
              Research Objectives (Leave unselected to auto-infer from decision type)
            </p>
            <div className="flex flex-wrap gap-2">
              {ALL_OBJECTIVES.map((objective) => {
                const active = selectedObjectives.includes(objective);
                return (
                  <button
                    key={objective}
                    type="button"
                    onClick={() => toggleObjective(objective)}
                    className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
                      active
                        ? "border-cyan-400 bg-cyan-400/15 text-cyan-200"
                        : "border-slate-700 bg-slate-950 text-slate-400 hover:border-slate-500"
                    }`}
                  >
                    {objective.replace(/_/g, " ")}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="flex items-center justify-between gap-4">
            {feedback ? (
              <p
                className={`text-sm ${
                  feedback.kind === "error" ? "text-rose-300" : "text-emerald-200"
                }`}
                role="status"
              >
                {feedback.text}
              </p>
            ) : (
              <span className="text-xs text-slate-500">
                Persists ResearchSession, ResearchSpecification, Iteration 1, Tasks, and State Events.
              </span>
            )}
            <button
              type="submit"
              disabled={busy || acquiring}
              className="shrink-0 rounded-xl bg-cyan-300 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {busy ? "Specifying & Planning…" : "Analyze Intent & Plan"}
            </button>
          </div>
        </form>
      </div>

      {activeSession && spec && (
        <div className="grid gap-6 lg:grid-cols-[1.15fr_1.85fr]">
          <div className="space-y-6">
            <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="flex items-center justify-between gap-3">
                <h3 className="text-base font-semibold text-slate-100">
                  Intent & Decision Specification
                </h3>
                <span className="rounded-md bg-violet-400/10 px-2.5 py-1 text-xs font-medium text-violet-200">
                  {spec.extraction_mode}
                </span>
              </div>
              <p className="mt-2 text-xs text-slate-400">{spec.reasoning_summary}</p>

              <dl className="mt-4 grid grid-cols-2 gap-3 text-xs">
                <SpecField label="Research Type" value={spec.research_type} />
                <SpecField label="Decision" value={spec.decision} />
                <SpecField label="Industry" value={spec.industry} />
                <SpecField label="Geography" value={spec.geography} />
                <SpecField label="Time Horizon" value={spec.time_horizon} />
                <SpecField label="State" value={activeSession.state} highlight />
              </dl>

              {activeStatus && (
                <div className="mt-5 rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs">
                  <div className="flex items-center justify-between">
                    <p className="font-medium text-slate-300">State Machine & Progress</p>
                    <span className="font-semibold text-emerald-200">
                      {Math.round(activeStatus.completion_score * 100)}% complete
                    </span>
                  </div>
                  <p className="mt-1 text-slate-400">
                    Iteration {activeStatus.current_iteration}/{activeStatus.budget.max_iterations} ·
                    Tasks {activeStatus.total_tasks}/{activeStatus.budget.max_tasks} · Next:{" "}
                    <span className="text-cyan-200">
                      {activeStatus.allowed_next_states.join(", ") || "Terminal"}
                    </span>
                  </p>
                </div>
              )}

              <button
                type="button"
                disabled={busy || acquiring || !hasPendingTasks}
                onClick={() => void handleAcquireSignals()}
                className="mt-4 w-full rounded-xl border border-emerald-400/40 bg-emerald-400/10 px-4 py-2.5 text-sm font-semibold text-emerald-200 transition hover:bg-emerald-400/20 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {acquiring
                  ? "Acquiring & Deduplicating Signals…"
                  : hasPendingTasks
                    ? "Acquire Signals (Next 2 Tasks)"
                    : "All Planned Tasks Completed"}
              </button>
            </article>

            <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-slate-100">State Transitions</h3>
                <span className="text-xs text-slate-400">
                  {activeSession.state_events.length} events
                </span>
              </div>
              <ol className="mt-3 max-h-72 space-y-2.5 overflow-y-auto pr-1">
                {activeSession.state_events.map((evt) => (
                  <li
                    key={evt.id}
                    className="rounded-xl border border-slate-800 bg-slate-950 p-3 text-xs"
                  >
                    <p className="font-medium text-cyan-200">
                      {evt.from_state ? `${evt.from_state} → ` : ""}
                      {evt.to_state}{" "}
                      <span className="text-slate-500">({evt.actor})</span>
                    </p>
                    <p className="mt-1 text-slate-300">{evt.message}</p>
                  </li>
                ))}
              </ol>
            </article>
          </div>

          <div className="space-y-6">
            <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-semibold text-slate-100">
                    Generated Research Tasks (Iteration {activeSession.current_iteration})
                  </h3>
                  <p className="text-xs text-slate-400">
                    Objective-aligned tasks executed by the Signal Acquisition Layer.
                  </p>
                </div>
                <span className="rounded-md bg-cyan-400/10 px-2.5 py-1 text-xs font-medium text-cyan-200">
                  {activeSession.tasks.length} tasks
                </span>
              </div>

              <ol className="mt-4 max-h-80 space-y-3 overflow-y-auto pr-1">
                {activeSession.tasks.map((task) => (
                  <li
                    key={task.id}
                    className="rounded-xl border border-slate-800 bg-slate-950 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-cyan-300">
                        P{task.priority} · {task.objective.replace(/_/g, " ")} · {task.task_type}
                      </span>
                      <span
                        className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                          task.status === "completed"
                            ? "bg-emerald-400/15 text-emerald-200"
                            : task.status === "needs_research"
                              ? "bg-amber-400/15 text-amber-200"
                              : "bg-slate-800 text-slate-300"
                        }`}
                      >
                        {task.status} ({task.attempt_count} attempts)
                      </span>
                    </div>
                    <p className="mt-1.5 text-sm font-medium text-slate-100">{task.title}</p>
                    <p className="mt-1 text-xs text-slate-400">{task.description}</p>
                  </li>
                ))}
              </ol>
            </article>

            <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-base font-semibold text-slate-100">
                    Acquired & Deduplicated Sources
                  </h3>
                  <p className="text-xs text-slate-400">
                    Canonicalized URLs, cleaned excerpts, and initial credibility scores.
                  </p>
                </div>
                {sourcesData && (
                  <div className="flex gap-2 text-xs">
                    <span className="rounded bg-slate-800 px-2.5 py-1 text-slate-200">
                      {sourcesData.total_sources} sources
                    </span>
                    {sourcesData.mock_sources > 0 && (
                      <span className="rounded bg-amber-400/15 px-2.5 py-1 text-amber-200">
                        {sourcesData.mock_sources} mock
                      </span>
                    )}
                  </div>
                )}
              </div>

              {!sourcesData || sourcesData.items.length === 0 ? (
                <p className="mt-4 text-xs text-slate-400">
                  No sources acquired yet. Click &ldquo;Acquire Signals (Next 2 Tasks)&rdquo; to
                  collect and clean evidence.
                </p>
              ) : (
                <div className="mt-4 max-h-80 space-y-3 overflow-y-auto pr-1">
                  {sourcesData.items.map((src) => (
                    <div
                      key={src.id}
                      className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-cyan-200">
                          {src.source_type} · credibility {Math.round(src.credibility_score * 100)}%
                        </span>
                        <div className="flex items-center gap-2">
                          {isClickableExternalUrl(src.canonical_url, src.is_mock) && (
                            <a
                              href={src.canonical_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="rounded border border-cyan-400/40 bg-cyan-400/10 px-2 py-0.5 text-[11px] font-semibold text-cyan-200 transition hover:bg-cyan-400/20"
                            >
                              Visit ↗
                            </a>
                          )}
                          <span
                            className={`rounded px-2 py-0.5 text-[11px] font-medium ${
                              src.is_mock
                                ? "bg-amber-400/15 text-amber-200"
                                : "bg-emerald-400/15 text-emerald-200"
                            }`}
                          >
                            {src.is_mock ? "MOCK SOURCE" : "LIVE SOURCE"}
                          </span>
                        </div>
                      </div>
                      {isClickableExternalUrl(src.canonical_url, src.is_mock) ? (
                        <>
                          <a
                            href={src.canonical_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-1 block text-sm font-medium text-slate-100 underline-offset-2 hover:text-cyan-200 hover:underline"
                          >
                            {src.title}
                          </a>
                          <a
                            href={src.canonical_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-0.5 block truncate text-[11px] text-cyan-300/80 hover:text-cyan-200 hover:underline"
                          >
                            {src.canonical_url}
                          </a>
                        </>
                      ) : (
                        <>
                          <p className="mt-1 text-sm font-medium text-slate-100">{src.title}</p>
                          <p className="mt-0.5 truncate text-[11px] text-slate-500">
                            {src.canonical_url}
                          </p>
                        </>
                      )}
                      {src.documents[0] && (
                        <p className="mt-2 text-slate-300">
                          {src.documents[0].cleaned_excerpt}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </article>

            <article className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-semibold text-slate-100">
                  Saved MarketMind Sessions
                </h3>
                <span className="text-xs text-slate-400">{sessions.length} total</span>
              </div>
              <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
                {sessions.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => void loadSession(item.id)}
                    className={`rounded-xl border p-3 text-left transition ${
                      activeSession.id === item.id
                        ? "border-cyan-400/60 bg-cyan-400/10"
                        : "border-slate-800 bg-slate-950 hover:border-slate-600"
                    }`}
                  >
                    <p className="truncate text-xs font-medium text-slate-100">{item.query}</p>
                    <p className="mt-1 text-[11px] text-slate-400">
                      {item.industry ?? "unclassified"} · {item.geography ?? "Global"} ·{" "}
                      {item.state} ({Math.round(item.completion_score * 100)}%)
                    </p>
                  </button>
                ))}
              </div>
            </article>
          </div>
        </div>
      )}

      {activeSession && (
        <>
          <MarketMindDashboard
            sessionId={activeSession.id}
            overview={overviewData}
            analytics={analyticsData}
            competitors={competitorsData}
            opportunities={opportunitiesData}
            recommendations={recommendationsData}
            claims={claimsData}
            graph={graphData}
            reports={reportsData}
            runningPipeline={runningPipeline}
            exportingFormat={exportingFormat}
            onRunFullPipeline={handleRunFullPipeline}
            onExportReport={handleExportReport}
          />
          <KnowledgeExplorerPanel
            sessionId={activeSession.id}
            hasSources={(sourcesData?.total_sources ?? 0) > 0}
            building={buildingKnowledge}
            claims={claimsData}
            graph={graphData}
            signals={signalsData}
            onBuildKnowledge={handleBuildKnowledge}
          />
          <IntelligenceAnalyticsPanel
            hasKnowledge={
              (claimsData?.total ?? 0) > 0 ||
              (signalsData?.total ?? 0) > 0 ||
              (graphData?.node_count ?? 0) > 0
            }
            calculating={calculating}
            analytics={analyticsData}
            competitors={competitorsData}
            insights={insightsData}
            onRecalculate={handleRecalculate}
          />
          <AutonomousLoopPanel
            evaluationData={evaluationData}
            continuing={continuing}
            onContinueLoop={handleContinueLoop}
          />
          <StrategicDecisionPanel
            canSynthesize={
              activeSession.state === "EVALUATING" ||
              activeSession.state === "SYNTHESIZING" ||
              activeSession.state === "COMPLETED"
            }
            synthesizing={synthesizing}
            opportunitiesData={opportunitiesData}
            recommendationsData={recommendationsData}
            onSynthesize={handleSynthesize}
          />
        </>
      )}
    </section>
  );
}

function SpecField({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: string;
  highlight?: boolean;
}) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950 p-2.5">
      <dt className="text-[11px] text-slate-500">{label}</dt>
      <dd
        className={`mt-0.5 truncate font-semibold ${
          highlight ? "text-emerald-200" : "text-slate-200"
        }`}
      >
        {value}
      </dd>
    </div>
  );
}
