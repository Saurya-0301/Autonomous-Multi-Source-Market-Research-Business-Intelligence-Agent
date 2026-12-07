"use client";

import type {
  SessionAnalyticsResponse,
  SessionCompetitorsResponse,
  SessionInsightsResponse,
} from "@/types/research";

type Props = {
  hasKnowledge: boolean;
  calculating: boolean;
  analytics: SessionAnalyticsResponse | null;
  competitors: SessionCompetitorsResponse | null;
  insights: SessionInsightsResponse | null;
  onRecalculate: () => Promise<void>;
};

export default function IntelligenceAnalyticsPanel({
  hasKnowledge,
  calculating,
  analytics,
  competitors,
  insights,
  onRecalculate,
}: Props) {
  const conf = analytics?.confidence_summary;

  return (
    <div className="mt-6 rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold tracking-[0.18em] text-emerald-300 uppercase">
            Layer 7–9 · Quantitative Analytics, Insights & Confidence
          </p>
          <h3 className="mt-1 text-xl font-semibold text-slate-50">
            Market Analytics, Trend Radar & Confidence Engine
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            Python quantitative calculations, trend lifecycle classification, competitor profiling,
            and multi-factor evidence confidence scoring.
          </p>
        </div>
        <button
          type="button"
          disabled={!hasKnowledge || calculating}
          onClick={() => void onRecalculate()}
          className="rounded-xl border border-emerald-400/40 bg-emerald-400/15 px-4 py-2 text-xs font-semibold text-emerald-200 transition hover:bg-emerald-400/25 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {calculating ? "Running Engines…" : "Run Analytics & Confidence Audit"}
        </button>
      </div>

      {conf && (
        <div className="mt-5 grid gap-3 sm:grid-cols-5">
          <StatTile
            label="Overall Confidence"
            value={`${Math.round(conf.overall_confidence * 100)}%`}
            tone="cyan"
          />
          <StatTile label="Total Claims" value={String(conf.total_claims)} tone="slate" />
          <StatTile label="Verified" value={String(conf.verified_claims)} tone="emerald" />
          <StatTile label="Conflicting" value={String(conf.conflicting_claims)} tone="rose" />
          <StatTile label="Unsupported" value={String(conf.unsupported_claims)} tone="amber" />
        </div>
      )}

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Market Metrics & Forecast</h4>
            <span className="text-xs text-cyan-200">
              {analytics ? `${analytics.metrics.length} metrics` : "0 metrics"}
            </span>
          </div>

          {analytics && (
            <div className="mt-3 space-y-3">
              <div
                className={`rounded-lg border p-2.5 text-xs ${
                  analytics.forecast.forecast_available
                    ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-200"
                    : "border-amber-400/30 bg-amber-400/10 text-amber-200"
                }`}
              >
                <strong>Forecasting:</strong> {analytics.forecast.reason}
              </div>

              {analytics.metrics.length > 0 ? (
                <div className="max-h-52 space-y-2 overflow-y-auto pr-1 text-xs">
                  {analytics.metrics.map((m) => (
                    <div
                      key={m.id}
                      className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-900/50 p-2.5"
                    >
                      <div>
                        <p className="font-semibold text-slate-100">
                          {m.metric_name} · {m.period}
                        </p>
                        <p className="text-[11px] text-slate-400">
                          {m.methodology} · {m.is_estimated ? "Estimated" : "Sourced"}
                        </p>
                      </div>
                      <span className="font-semibold text-cyan-200">
                        {m.value} {m.unit}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500">No quantitative sizing/growth metrics yet.</p>
              )}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Trend Radar</h4>
            <span className="text-xs text-emerald-200">
              {analytics ? `${analytics.trends.length} trends` : "0 trends"}
            </span>
          </div>
          {analytics && analytics.trends.length > 0 ? (
            <div className="mt-3 max-h-60 space-y-2 overflow-y-auto pr-1 text-xs">
              {analytics.trends.map((trend) => (
                <div key={trend.id} className="rounded-lg border border-slate-800 bg-slate-900/50 p-2.5">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-100">{trend.name}</span>
                    <span className="rounded bg-cyan-400/15 px-2 py-0.5 text-[11px] font-medium text-cyan-200">
                      {trend.stage} · {Math.round(trend.evidence_strength * 100)}%
                    </span>
                  </div>
                  <p className="mt-1 text-slate-400">
                    {trend.mention_frequency} mention(s) · {trend.source_diversity} source(s)
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">Run analytics to classify trends.</p>
          )}
        </div>
      </div>

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Competitive Intelligence</h4>
            <span className="text-xs text-slate-400">
              {competitors ? `${competitors.total} competitors` : "0 competitors"}
            </span>
          </div>
          {competitors && competitors.items.length > 0 ? (
            <div className="mt-3 max-h-60 space-y-2.5 overflow-y-auto pr-1 text-xs">
              {competitors.items.map((comp) => (
                <div key={comp.id} className="rounded-lg border border-slate-800 p-3">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-slate-100">{comp.name}</span>
                    <span className="text-cyan-200">
                      presence {Math.round(comp.market_presence_score * 100)}%
                    </span>
                  </div>
                  <p className="mt-1 text-slate-300">{comp.positioning}</p>
                  <p className="mt-1 text-[11px] text-slate-500">
                    Pricing: {comp.pricing_summary} · Funding: {comp.funding_summary}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">No competitor profiles generated yet.</p>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Discovered Insights</h4>
            <span className="text-xs text-violet-200">
              {insights ? `${insights.total} insights` : "0 insights"}
            </span>
          </div>
          {insights && insights.items.length > 0 ? (
            <div className="mt-3 max-h-60 space-y-2.5 overflow-y-auto pr-1 text-xs">
              {insights.items.map((ins) => (
                <div key={ins.id} className="rounded-lg border border-slate-800 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-violet-200">
                      {ins.category} · {ins.impact} impact
                    </span>
                    <span className="text-slate-400">
                      conf {Math.round(ins.confidence * 100)}% · {ins.supporting_evidence_ids.length} evidence
                    </span>
                  </div>
                  <p className="mt-1 font-medium text-slate-100">{ins.title}</p>
                  <p className="mt-1 text-slate-300">{ins.description}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">Run analytics to discover insights.</p>
          )}
        </div>
      </div>
    </div>
  );
}

function StatTile({
  label,
  value,
  tone,
}: {
  label: string;
  value: string;
  tone: "cyan" | "slate" | "emerald" | "rose" | "amber";
}) {
  const toneClass = {
    cyan: "text-cyan-200",
    slate: "text-slate-100",
    emerald: "text-emerald-200",
    rose: "text-rose-200",
    amber: "text-amber-200",
  }[tone];
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">
      <p className="text-[11px] text-slate-400">{label}</p>
      <p className={`mt-1 text-lg font-semibold ${toneClass}`}>{value}</p>
    </div>
  );
}

