import { apiBaseUrl, apiFetch } from "@/lib/api-client";
import type {
  AcquireSignalsResponse,
  BuildKnowledgeResponse,
  ContinueResearchResponse,
  DashboardOverviewResponse,
  KnowledgeGraphSnapshot,
  RecalculateIntelligenceResponse,
  ResearchCreatePayload,
  ResearchSessionDetail,
  ResearchSessionSummary,
  ResearchStatusDetail,
  SemanticSearchResponse,
  SessionAnalyticsResponse,
  SessionClaimsResponse,
  SessionCompetitorsResponse,
  SessionEvaluationResponse,
  SessionFollowUpResponse,
  SessionInsightsResponse,
  SessionOpportunitiesResponse,
  SessionRecommendationsResponse,
  SessionReportsResponse,
  SessionSignalsResponse,
  SessionSourcesResponse,
  SynthesizeDecisionsResponse,
} from "@/types/research";

export function createResearchSession(payload: ResearchCreatePayload): Promise<ResearchSessionDetail> {
  return apiFetch<ResearchSessionDetail>("/research", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listResearchSessions(): Promise<ResearchSessionSummary[]> {
  return apiFetch<ResearchSessionSummary[]>("/research");
}

export function getResearchSession(sessionId: string): Promise<ResearchSessionDetail> {
  return apiFetch<ResearchSessionDetail>(`/research/${sessionId}`);
}

export function getResearchStatus(sessionId: string): Promise<ResearchStatusDetail> {
  return apiFetch<ResearchStatusDetail>(`/research/${sessionId}/status`);
}

export function acquireResearchSignals(
  sessionId: string,
  maxTasks = 2
): Promise<AcquireSignalsResponse> {
  return apiFetch<AcquireSignalsResponse>(`/research/${sessionId}/acquire`, {
    method: "POST",
    body: JSON.stringify({ max_tasks: maxTasks, max_results_per_query: 3 }),
  });
}

export function getResearchSources(sessionId: string): Promise<SessionSourcesResponse> {
  return apiFetch<SessionSourcesResponse>(`/research/${sessionId}/sources`);
}

export function buildKnowledgeLayer(sessionId: string): Promise<BuildKnowledgeResponse> {
  return apiFetch<BuildKnowledgeResponse>(`/research/${sessionId}/knowledge/build`, {
    method: "POST",
  });
}

export function getSessionClaims(sessionId: string): Promise<SessionClaimsResponse> {
  return apiFetch<SessionClaimsResponse>(`/research/${sessionId}/claims`);
}

export function getKnowledgeGraph(sessionId: string): Promise<KnowledgeGraphSnapshot> {
  return apiFetch<KnowledgeGraphSnapshot>(`/research/${sessionId}/knowledge-graph`);
}

export function getSessionSignals(sessionId: string): Promise<SessionSignalsResponse> {
  return apiFetch<SessionSignalsResponse>(`/research/${sessionId}/signals`);
}

export function searchSemanticKnowledge(
  query: string,
  sessionId?: string
): Promise<SemanticSearchResponse> {
  const params = new URLSearchParams({ q: query, top_k: "5" });
  if (sessionId) params.set("session_id", sessionId);
  return apiFetch<SemanticSearchResponse>(`/research/knowledge/search?${params.toString()}`);
}

export function recalculateIntelligence(sessionId: string): Promise<RecalculateIntelligenceResponse> {
  return apiFetch<RecalculateIntelligenceResponse>(`/research/${sessionId}/recalculate`, {
    method: "POST",
  });
}

export function getSessionAnalytics(sessionId: string): Promise<SessionAnalyticsResponse> {
  return apiFetch<SessionAnalyticsResponse>(`/research/${sessionId}/analytics`);
}

export function getSessionCompetitors(sessionId: string): Promise<SessionCompetitorsResponse> {
  return apiFetch<SessionCompetitorsResponse>(`/research/${sessionId}/competitors`);
}

export function getSessionInsights(sessionId: string): Promise<SessionInsightsResponse> {
  return apiFetch<SessionInsightsResponse>(`/research/${sessionId}/insights`);
}

export function getSessionEvaluation(sessionId: string): Promise<SessionEvaluationResponse> {
  return apiFetch<SessionEvaluationResponse>(`/research/${sessionId}/evaluation`);
}

export function continueAutonomousResearch(
  sessionId: string,
  maxCycles = 1,
  maxTasksPerCycle = 2
): Promise<ContinueResearchResponse> {
  return apiFetch<ContinueResearchResponse>(`/research/${sessionId}/continue`, {
    method: "POST",
    body: JSON.stringify({ max_cycles: maxCycles, max_tasks_per_cycle: maxTasksPerCycle }),
  });
}

export function synthesizeStrategicDecisions(
  sessionId: string
): Promise<SynthesizeDecisionsResponse> {
  return apiFetch<SynthesizeDecisionsResponse>(`/research/${sessionId}/synthesize`, {
    method: "POST",
  });
}

export function getSessionOpportunities(
  sessionId: string
): Promise<SessionOpportunitiesResponse> {
  return apiFetch<SessionOpportunitiesResponse>(`/research/${sessionId}/opportunities`);
}

export function getSessionRecommendations(
  sessionId: string
): Promise<SessionRecommendationsResponse> {
  return apiFetch<SessionRecommendationsResponse>(`/research/${sessionId}/recommendations`);
}

export function getDashboardOverview(sessionId: string): Promise<DashboardOverviewResponse> {
  return apiFetch<DashboardOverviewResponse>(`/research/${sessionId}/dashboard-overview`);
}

export function askSessionFollowUp(
  sessionId: string,
  question: string
): Promise<SessionFollowUpResponse> {
  return apiFetch<SessionFollowUpResponse>(`/research/${sessionId}/ask`, {
    method: "POST",
    body: JSON.stringify({ question }),
  });
}

export function listSessionReports(sessionId: string): Promise<SessionReportsResponse> {
  return apiFetch<SessionReportsResponse>(`/research/${sessionId}/reports`);
}

export async function exportSessionReport(
  sessionId: string,
  format: "docx" | "pdf"
): Promise<{ filename: string; reportId: string | null; sizeBytes: number }> {
  const response = await fetch(`${apiBaseUrl}/research/${sessionId}/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ format }),
  });

  if (!response.ok) {
    let message = `Report export failed with status ${response.status}`;
    try {
      const payload = (await response.json()) as { detail?: string; error?: { message?: string } };
      message = payload.error?.message ?? payload.detail ?? message;
    } catch {
      // Non-JSON error body
    }
    throw new Error(message);
  }

  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match?.[1] ?? `marketmind-intelligence-report.${format}`;
  const reportId = response.headers.get("X-Report-ID");

  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(objectUrl);

  return { filename, reportId, sizeBytes: blob.size };
}
