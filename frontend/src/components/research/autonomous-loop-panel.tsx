"use client";

import type { SessionEvaluationResponse } from "@/types/research";

type Props = {
  evaluationData: SessionEvaluationResponse | null;
  continuing: boolean;
  onContinueLoop: () => Promise<void>;
};

export default function AutonomousLoopPanel({
  evaluationData,
  continuing,
  onContinueLoop,
}: Props) {
  const evalReport = evaluationData?.evaluation;

  return (
    <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold tracking-[0.18em] text-amber-300 uppercase">
            Layer 10 · Autonomous Research Feedback Loop
          </p>
          <h3 className="mt-1 text-xl font-semibold text-slate-50">
            Gap Detection, Replanning & Budget Guardrails
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            Continuously evaluates missing objectives, conflicts, diversity, and budgets to trigger
            targeted follow-up research or halt safely.
          </p>
        </div>

        <button
          type="button"
          disabled={!evaluationData || continuing || Boolean(evalReport?.should_stop)}
          onClick={() => void onContinueLoop()}
          className="rounded-xl border border-amber-400/40 bg-amber-400/15 px-4 py-2 text-xs font-semibold text-amber-200 transition hover:bg-amber-400/25 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {continuing
            ? "Executing Feedback Cycle…"
            : evalReport?.should_stop
              ? `Stopped (${evalReport.stop_reason ?? "complete"})`
              : "Run Autonomous Feedback Cycle"}
        </button>
      </div>

      {evaluationData && evalReport && (
        <div className="mt-5 space-y-4">
          <div className="grid gap-3 sm:grid-cols-5">
            <MetricBox
              label="Objective Coverage"
              value={`${Math.round(evalReport.objective_coverage_ratio * 100)}%`}
            />
            <MetricBox
              label="Iteration Budget"
              value={`${evaluationData.current_iteration} / ${evaluationData.budget.max_iterations}`}
            />
            <MetricBox
              label="Task Budget"
              value={`${evaluationData.total_tasks} / ${evaluationData.budget.max_tasks}`}
            />
            <MetricBox
              label="Source Diversity"
              value={`${evalReport.source_diversity_count} domain(s)`}
            />
            <MetricBox
              label="Next Action"
              value={evalReport.next_action.replace(/_/g, " ")}
            />
          </div>

          {evalReport.should_stop && (
            <div className="rounded-xl border border-emerald-400/30 bg-emerald-400/10 p-3 text-xs text-emerald-200">
              <strong>Stop Condition Reached:</strong> <code>{evalReport.stop_reason}</code>. Session
              is ready for Phase 7 Strategic Decision Intelligence.
            </div>
          )}

          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-semibold text-slate-100">Prioritized Research Gaps</h4>
              <span className="text-xs text-amber-200">{evalReport.gaps.length} gap(s)</span>
            </div>

            {evalReport.gaps.length > 0 ? (
              <div className="mt-3 max-h-60 space-y-2.5 overflow-y-auto pr-1 text-xs">
                {evalReport.gaps.map((gap) => (
                  <div key={gap.gap_id} className="rounded-lg border border-slate-800 p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-amber-200">
                        {gap.severity.toUpperCase()} · {gap.gap_type} · priority {gap.priority_score}
                      </span>
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-cyan-200">
                        {gap.recommended_action}
                      </span>
                    </div>
                    <p className="mt-1 font-medium text-slate-100">{gap.title}</p>
                    <p className="mt-0.5 text-slate-400">{gap.description}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-500">No open research gaps detected.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function MetricBox({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">
      <p className="text-[11px] text-slate-400">{label}</p>
      <p className="mt-1 truncate text-sm font-semibold text-slate-100">{value}</p>
    </div>
  );
}

