"use client";

import type {
  SessionOpportunitiesResponse,
  SessionRecommendationsResponse,
} from "@/types/research";

type Props = {
  canSynthesize: boolean;
  synthesizing: boolean;
  opportunitiesData: SessionOpportunitiesResponse | null;
  recommendationsData: SessionRecommendationsResponse | null;
  onSynthesize: () => Promise<void>;
};

export default function StrategicDecisionPanel({
  canSynthesize,
  synthesizing,
  opportunitiesData,
  recommendationsData,
  onSynthesize,
}: Props) {
  const opps = opportunitiesData?.opportunities ?? [];
  const risks = opportunitiesData?.risks ?? [];
  const recs = recommendationsData?.recommendations ?? [];
  const scenarios = recommendationsData?.scenarios ?? [];

  return (
    <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold tracking-[0.18em] text-cyan-300 uppercase">
            Layer 11 · Strategic Decision Intelligence
          </p>
          <h3 className="mt-1 text-xl font-semibold text-slate-50">
            Opportunities, Risk Matrix, Scenarios & Recommendations
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            Explainable opportunity scoring, categorized risks, optimistic/base/pessimistic
            scenarios, and prioritized strategic actions.
          </p>
        </div>

        <button
          type="button"
          disabled={!canSynthesize || synthesizing}
          onClick={() => void onSynthesize()}
          className="rounded-xl border border-cyan-400/40 bg-cyan-400/15 px-4 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-400/25 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {synthesizing ? "Synthesizing Strategy…" : "Synthesize Strategic Decisions"}
        </button>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Opportunity Explorer</h4>
            <span className="text-xs text-emerald-200">{opps.length} scored</span>
          </div>

          {opps.length > 0 ? (
            <div className="mt-3 space-y-3 text-xs">
              {opps.map((opp) => (
                <div key={opp.id} className="rounded-lg border border-slate-800 p-3.5">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-sm font-semibold text-slate-100">{opp.title}</span>
                    <span className="rounded bg-emerald-400/15 px-2.5 py-0.5 font-semibold text-emerald-200">
                      Score {Math.round(opp.overall_score * 100)}/100
                    </span>
                  </div>
                  {opp.is_data_limited && (
                    <span className="mt-1.5 inline-block rounded bg-amber-400/15 px-2 py-0.5 text-[11px] text-amber-200">
                      Directional Score · Data Limited / Mock Evidence
                    </span>
                  )}
                  <p className="mt-1.5 text-slate-300">{opp.description}</p>
                  <div className="mt-2.5 grid grid-cols-3 gap-2 text-[11px] text-slate-400">
                    <span>Demand: {Math.round(opp.demand_score * 100)}%</span>
                    <span>Growth: {Math.round(opp.growth_score * 100)}%</span>
                    <span>Competition: {Math.round(opp.competition_intensity * 100)}%</span>
                    <span>Barriers: {Math.round(opp.entry_barrier_score * 100)}%</span>
                    <span>Regulatory: {Math.round(opp.regulatory_score * 100)}%</span>
                    <span>Confidence: {Math.round(opp.confidence * 100)}%</span>
                  </div>
                  <p className="mt-2 text-[11px] text-slate-500">{opp.score_explanation}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">
              Run strategic synthesis to generate explainable opportunity scores.
            </p>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Strategic Risk Matrix</h4>
            <span className="text-xs text-rose-200">{risks.length} risks</span>
          </div>
          {risks.length > 0 ? (
            <div className="mt-3 max-h-80 space-y-2.5 overflow-y-auto pr-1 text-xs">
              {risks.map((risk) => (
                <div key={risk.id} className="rounded-lg border border-slate-800 p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-rose-200">
                      {risk.category.toUpperCase()} · {risk.severity} severity
                    </span>
                    <span className="text-[11px] text-slate-400">
                      likelihood: {risk.likelihood}
                    </span>
                  </div>
                  <p className="mt-1 font-medium text-slate-100">{risk.title}</p>
                  <p className="mt-0.5 text-slate-400">{risk.description}</p>
                  <p className="mt-1.5 text-[11px] text-emerald-200">
                    <strong>Mitigation:</strong> {risk.mitigation}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">No risk assessment generated yet.</p>
          )}
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Strategic Recommendations</h4>
            <span className="text-xs text-cyan-200">{recs.length} actions</span>
          </div>
          {recs.length > 0 ? (
            <div className="mt-3 space-y-3 text-xs">
              {recs.map((rec) => (
                <div key={rec.id} className="rounded-lg border border-slate-800 p-3.5">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-cyan-300">
                      Priority {rec.priority} · {rec.time_horizon}
                    </span>
                    <span className="text-slate-400">
                      conf {Math.round(rec.confidence * 100)}%
                    </span>
                  </div>
                  <p className="mt-1 text-sm font-semibold text-slate-100">{rec.title}</p>
                  <p className="mt-1 text-slate-200">{rec.recommended_strategy}</p>
                  <p className="mt-1.5 text-[11px] text-slate-400">
                    <strong>Benefits:</strong> {rec.expected_benefits}
                  </p>
                  <p className="mt-1 text-[11px] text-slate-400">
                    <strong>Resources:</strong> {rec.required_resources}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">No recommendations synthesized yet.</p>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Scenario Analysis</h4>
            <span className="text-xs text-violet-200">{scenarios.length} scenarios</span>
          </div>
          {scenarios.length > 0 ? (
            <div className="mt-3 space-y-2.5 text-xs">
              {scenarios.map((sc) => (
                <div key={sc.id} className="rounded-lg border border-slate-800 p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-violet-200 uppercase">
                      {sc.scenario_type}
                    </span>
                    <span className="text-slate-400">
                      conf {Math.round(sc.confidence * 100)}%
                    </span>
                  </div>
                  <p className="mt-1 font-medium text-slate-100">{sc.title}</p>
                  <p className="mt-0.5 text-slate-300">{sc.narrative}</p>
                  <ul className="mt-1.5 list-inside list-disc space-y-0.5 text-[11px] text-slate-400">
                    {sc.assumptions.map((a) => (
                      <li key={a}>{a}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">No scenario projections generated yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}

