"use client";

import { FormEvent, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type Task = {
  id: string;
  title: string;
  description: string;
  priority: number;
  status: string;
  attempt_count: number;
  evidence_count: number;
};

type ResearchSession = {
  id: string;
  query: string;
  status: string;
  tasks: Task[];
  plan_revisions: { version: number; rationale: string }[];
  events: { actor: string; event_type: string; message: string }[];
};

type AuditRun = {
  status: string;
  summary: Record<string, number>;
  claims: {
    id: string;
    text: string;
    verification_status: string;
    quality_score: number;
    source_url: string;
  }[];
  findings: { category: string; severity: string; explanation: string }[];
};

type SessionSummary = {
  id: string;
  query: string;
  status: string;
  created_at: string;
  task_count: number;
};

type DashboardMetrics = {
  total_tasks: number;
  completed_tasks: number;
  total_evidence: number;
  status_counts: Record<string, number>;
  quality_distribution: Record<string, number>;
  latest_audit_status: string | null;
  tasks: { title: string; status: string; evidence_count: number; attempt_count: number }[];
};

const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

export default function SessionWorkspace() {
  const [query, setQuery] = useState("Assess opportunities and risks in the Indian EV market.");
  const [session, setSession] = useState<ResearchSession | null>(null);
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [auditRun, setAuditRun] = useState<AuditRun | null>(null);
  const [status, setStatus] = useState<"idle" | "loading" | "saving" | "running" | "auditing" | "error">("idle");
  const [message, setMessage] = useState("");

  useEffect(() => {
    void loadSessionHistory();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const busy = status === "loading" || status === "saving" || status === "running" || status === "auditing";

  async function loadSessionHistory() {
    try {
      const response = await fetch(`${apiBaseUrl}/research-sessions`);
      const data = (await response.json()) as SessionSummary[] | { detail?: string };
      if (!response.ok || !Array.isArray(data)) {
        throw new Error("detail" in data ? data.detail : "Could not load saved sessions.");
      }
      setSessions(data);
      if (!session && data[0]) {
        await loadSavedSession(data[0].id, false);
      }
    } catch {
      // The page remains useful before the backend is started; visible actions explain connection failures.
    }
  }

  async function refreshMetrics(sessionId: string) {
    const response = await fetch(`${apiBaseUrl}/research-sessions/${sessionId}/dashboard`);
    const data = (await response.json()) as DashboardMetrics | { detail?: string };
    if (!response.ok) {
      throw new Error("detail" in data ? data.detail : "Could not load dashboard metrics.");
    }
    setMetrics(data as DashboardMetrics);
  }

  async function loadSavedSession(sessionId: string, showMessage = true, clearAudit = true) {
    setStatus("loading");
    try {
      const response = await fetch(`${apiBaseUrl}/research-sessions/${sessionId}`);
      const data = (await response.json()) as ResearchSession | { detail?: string };
      if (!response.ok) {
        throw new Error("detail" in data ? data.detail : "The saved session could not be loaded.");
      }
      setSession(data as ResearchSession);
      if (clearAudit) setAuditRun(null);
      await refreshMetrics(sessionId);
      if (showMessage) setMessage("Loaded a persisted session from SQLite. Completed work was not repeated.");
      setStatus("idle");
    } catch (error) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Could not load the saved session.");
    }
  }

  async function createSession(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus("saving");
    setMessage("");

    try {
      const response = await fetch(`${apiBaseUrl}/research-sessions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });
      const data = (await response.json()) as ResearchSession | { detail?: string };
      if (!response.ok) {
        throw new Error("detail" in data ? data.detail : "The research session could not be created.");
      }

      setSession(data as ResearchSession);
      setAuditRun(null);
      await refreshMetrics((data as ResearchSession).id);
      await loadSessionHistory();
      setMessage("Saved the first plan to SQLite. The research tasks can now survive a restart.");
      setStatus("idle");
    } catch (error) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Could not reach the backend API.");
    }
  }

  async function runNextTask() {
    if (!session) return;
    setStatus("running");
    setMessage("");

    try {
      const response = await fetch(`${apiBaseUrl}/research-sessions/${session.id}/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ max_tasks: 1 }),
      });
      const data = (await response.json()) as ResearchSession | { detail?: string };
      if (!response.ok) {
        throw new Error("detail" in data ? data.detail : "The research task could not run.");
      }

      setSession(data as ResearchSession);
      await refreshMetrics((data as ResearchSession).id);
      await loadSessionHistory();
      setMessage("Saved the search attempt and source evidence for the next task.");
      setStatus("idle");
    } catch (error) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Could not run the research task.");
    }
  }

  async function runAudit() {
    if (!session) return;
    setStatus("auditing");
    setMessage("");

    try {
      const response = await fetch(`${apiBaseUrl}/research-sessions/${session.id}/audit`, { method: "POST" });
      const data = (await response.json()) as AuditRun | { detail?: string };
      if (!response.ok) {
        throw new Error("detail" in data ? data.detail : "The evidence audit could not run.");
      }

      const result = data as AuditRun;
      setAuditRun(result);
      await loadSavedSession(session.id, false, false);
      setMessage(
        result.status === "completed"
          ? "Audited persisted evidence. Review any conflict before using a statistic in the report."
          : "No comparable numeric claims were found yet. Research another task, then audit again."
      );
      setStatus("idle");
    } catch (error) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Could not audit the saved evidence.");
    }
  }

  return (
    <section className="mt-10 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 sm:p-8">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-sm font-semibold tracking-[0.16em] text-cyan-300">MEMBER 3 · PERSISTENT MEMORY</p>
          <h2 className="mt-2 text-2xl font-semibold">Create a research session</h2>
          <p className="mt-2 max-w-2xl text-slate-400">
            A session stores the question, plan version, task queue, and agent events before any search begins.
          </p>
        </div>
        <span className="w-fit rounded-md bg-emerald-400/10 px-3 py-1 text-sm text-emerald-200">SQLite ready</span>
      </div>

      <form className="mt-6 flex flex-col gap-3 sm:flex-row" onSubmit={createSession}>
        <label className="sr-only" htmlFor="research-question">Research question</label>
        <input
          id="research-question"
          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-slate-100 outline-none placeholder:text-slate-600 focus:border-cyan-300"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          minLength={12}
          required
        />
        <button
          className="rounded-lg bg-cyan-300 px-5 py-3 font-semibold text-slate-950 transition hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={busy}
          type="submit"
        >
          {status === "saving" ? "Saving plan…" : "Plan research"}
        </button>
      </form>

      {message && (
        <p className={`mt-4 text-sm ${status === "error" ? "text-rose-300" : "text-emerald-200"}`} role="status">
          {message}
        </p>
      )}

      {session && (
        <div className="mt-7 grid gap-5 lg:grid-cols-[1.7fr_1fr]">
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-5">
            <div className="flex items-center justify-between gap-4">
              <h3 className="font-semibold">Prioritized task queue</h3>
              <span className="text-sm text-cyan-200">{session.tasks.length} tasks</span>
            </div>
            <ol className="mt-4 space-y-3">
              {session.tasks.map((task) => (
                <li className="rounded-lg border border-slate-800 p-3" key={task.id}>
                  <p className="text-sm font-medium text-cyan-200">Priority {task.priority} · {task.status}</p>
                  <p className="mt-1 font-medium">{task.title}</p>
                  <p className="mt-1 text-sm text-slate-400">{task.description}</p>
                  <p className="mt-2 text-xs text-slate-500">{task.evidence_count} sources · {task.attempt_count} attempts</p>
                </li>
              ))}
            </ol>
          </div>
          <aside className="rounded-xl border border-slate-800 bg-slate-950 p-5">
            <h3 className="font-semibold">Durable workflow record</h3>
            <p className="mt-3 text-sm text-slate-400">Session status</p>
            <p className="text-lg font-medium text-emerald-200">{session.status}</p>
            <p className="mt-5 text-sm text-slate-400">Plan version</p>
            <p className="text-lg font-medium">v{session.plan_revisions[0]?.version}</p>
            <p className="mt-5 text-sm text-slate-400">Latest agent event</p>
            <p className="mt-1 text-sm text-slate-200">{session.events.at(-1)?.message}</p>
            <button
              className="mt-6 w-full rounded-lg border border-cyan-300/50 px-3 py-2 text-sm font-semibold text-cyan-200 transition hover:bg-cyan-300/10 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={busy}
              onClick={runNextTask}
              type="button"
            >
              {status === "running" ? "Researching…" : "Research next task"}
            </button>
            <button
              className="mt-3 w-full rounded-lg border border-violet-300/50 px-3 py-2 text-sm font-semibold text-violet-200 transition hover:bg-violet-300/10 disabled:cursor-not-allowed disabled:opacity-60"
              disabled={busy}
              onClick={runAudit}
              type="button"
            >
              {status === "auditing" ? "Auditing evidence…" : "Audit evidence"}
            </button>
            <a
              className="mt-3 block w-full rounded-lg border border-emerald-300/50 px-3 py-2 text-center text-sm font-semibold text-emerald-200 transition hover:bg-emerald-300/10"
              href={`${apiBaseUrl}/research-sessions/${session.id}/report.docx`}
            >
              Download DOCX report
            </a>
          </aside>
        </div>
      )}

      {auditRun && (
        <div className="mt-5 rounded-xl border border-violet-400/25 bg-slate-950 p-5">
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm font-semibold tracking-[0.16em] text-violet-300">MEMBER 2 · EVIDENCE VERIFICATION</p>
              <h3 className="mt-1 font-semibold">Explainable audit results</h3>
            </div>
            <span className="w-fit rounded-md bg-violet-400/10 px-3 py-1 text-sm text-violet-200">{auditRun.status}</span>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-3">
            <p className="rounded-lg border border-slate-800 p-3 text-sm text-slate-300"><span className="block text-xl font-semibold text-emerald-200">{auditRun.summary.verified_claims ?? 0}</span> verified claims</p>
            <p className="rounded-lg border border-slate-800 p-3 text-sm text-slate-300"><span className="block text-xl font-semibold text-rose-200">{auditRun.summary.conflicting_claims ?? 0}</span> conflicting claims</p>
            <p className="rounded-lg border border-slate-800 p-3 text-sm text-slate-300"><span className="block text-xl font-semibold text-amber-200">{auditRun.summary.unsupported_claims ?? 0}</span> unsupported claims</p>
          </div>
          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <div>
              <h4 className="text-sm font-medium text-slate-200">Findings</h4>
              <div className="mt-2 space-y-2">
                {auditRun.findings.map((finding, index) => (
                  <p className="rounded-lg border border-slate-800 p-3 text-sm text-slate-300" key={`${finding.category}-${index}`}>
                    <span className="font-medium text-violet-200">{finding.category} · {finding.severity}</span><br />{finding.explanation}
                  </p>
                ))}
              </div>
            </div>
            <div>
              <h4 className="text-sm font-medium text-slate-200">Extracted claims</h4>
              <div className="mt-2 space-y-2">
                {auditRun.claims.map((claim) => (
                  <a className="block rounded-lg border border-slate-800 p-3 text-sm text-slate-300 transition hover:border-violet-300/50" href={claim.source_url} key={claim.id} rel="noreferrer" target="_blank">
                    <span className="font-medium text-cyan-200">{claim.verification_status}</span> · quality {Math.round(claim.quality_score)}/100
                    <span className="mt-1 block">{claim.text}</span>
                  </a>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="mt-5 grid gap-5 lg:grid-cols-[1fr_1.7fr]">
        <section className="rounded-xl border border-slate-800 bg-slate-950 p-5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="text-sm font-semibold tracking-[0.16em] text-emerald-300">MEMBER 3 · SESSION MEMORY</p>
              <h3 className="mt-1 font-semibold">Saved research sessions</h3>
            </div>
            <span className="rounded-md bg-emerald-400/10 px-2 py-1 text-xs text-emerald-200">{sessions.length} saved</span>
          </div>
          <div className="mt-4 space-y-2">
            {sessions.length === 0 ? (
              <p className="text-sm text-slate-400">Start the backend to load saved research sessions.</p>
            ) : sessions.map((savedSession) => (
              <button
                className={`w-full rounded-lg border p-3 text-left transition ${session?.id === savedSession.id ? "border-emerald-300/60 bg-emerald-300/10" : "border-slate-800 hover:border-slate-600"}`}
                disabled={busy}
                key={savedSession.id}
                onClick={() => void loadSavedSession(savedSession.id)}
                type="button"
              >
                <span className="block truncate text-sm font-medium text-slate-100">{savedSession.query}</span>
                <span className="mt-1 block text-xs text-slate-400">{savedSession.status} · {savedSession.task_count} tasks · {new Date(savedSession.created_at).toLocaleDateString()}</span>
              </button>
            ))}
          </div>
        </section>

        {metrics && (
          <section className="rounded-xl border border-slate-800 bg-slate-950 p-5">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="text-sm font-semibold tracking-[0.16em] text-emerald-300">MEMBER 3 · BUSINESS INTELLIGENCE</p>
                <h3 className="mt-1 font-semibold">Persistent research metrics</h3>
              </div>
              <span className="w-fit rounded-md bg-cyan-400/10 px-2 py-1 text-xs text-cyan-200">audit: {metrics.latest_audit_status ?? "not run"}</span>
            </div>
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <MetricCard label="Task progress" value={`${metrics.completed_tasks}/${metrics.total_tasks}`} />
              <MetricCard label="Sources saved" value={String(metrics.total_evidence)} />
              <MetricCard label="Plan status" value={session?.status ?? "unknown"} />
            </div>
            <div className="mt-5 grid gap-5 md:grid-cols-2">
              <div>
                <h4 className="text-sm font-medium text-slate-200">Sources per task</h4>
                <div className="mt-3 h-64 rounded-lg border border-slate-800 bg-slate-900/50 p-2">
                  <ResponsiveContainer height="100%" width="100%">
                    <BarChart data={metrics.tasks.map((task) => ({ name: task.title.length > 22 ? `${task.title.slice(0, 22)}…` : task.title, sources: task.evidence_count }))} layout="vertical" margin={{ top: 4, right: 16, bottom: 4, left: 12 }}>
                      <CartesianGrid horizontal={false} stroke="#1e293b" />
                      <XAxis allowDecimals={false} stroke="#94a3b8" tick={{ fontSize: 11 }} type="number" />
                      <YAxis dataKey="name" stroke="#94a3b8" tick={{ fontSize: 10 }} type="category" width={124} />
                      <Tooltip contentStyle={{ background: "#020617", border: "1px solid #334155", borderRadius: "8px" }} cursor={{ fill: "#0f172a" }} />
                      <Bar dataKey="sources" fill="#67e8f9" name="Saved sources" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
              <div>
                <h4 className="text-sm font-medium text-slate-200">Evidence quality distribution</h4>
                <div className="mt-3 h-64 rounded-lg border border-slate-800 bg-slate-900/50 p-2">
                  <ResponsiveContainer height="100%" width="100%">
                    <PieChart>
                      <Pie data={(["high", "medium", "low"] as const).map((band) => ({ name: `${band} quality`, value: metrics.quality_distribution[band] ?? 0, color: band === "high" ? "#6ee7b7" : band === "medium" ? "#fcd34d" : "#fda4af" }))} dataKey="value" innerRadius={45} outerRadius={76} paddingAngle={3}>
                        {(["high", "medium", "low"] as const).map((band) => <Cell fill={band === "high" ? "#6ee7b7" : band === "medium" ? "#fcd34d" : "#fda4af"} key={band} />)}
                      </Pie>
                      <Tooltip contentStyle={{ background: "#020617", border: "1px solid #334155", borderRadius: "8px" }} />
                    </PieChart>
                  </ResponsiveContainer>
                  <div className="-mt-2 flex justify-center gap-3 text-xs text-slate-400">
                    {(["high", "medium", "low"] as const).map((band) => <span key={band}><i className={`mr-1 inline-block h-2 w-2 rounded-full ${band === "high" ? "bg-emerald-300" : band === "medium" ? "bg-amber-300" : "bg-rose-300"}`} />{band}: {metrics.quality_distribution[band] ?? 0}</span>)}
                  </div>
                </div>
              </div>
            </div>
          </section>
        )}
      </div>
    </section>
  );
}

function MetricCard({ label, value }: { label: string; value: string }) {
  return <div className="rounded-lg border border-slate-800 p-3"><p className="text-xs text-slate-400">{label}</p><p className="mt-1 truncate text-lg font-semibold text-emerald-200">{value}</p></div>;
}

