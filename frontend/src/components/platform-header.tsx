"use client";

import { useEffect, useState } from "react";
import { fetchReadiness } from "@/lib/api-client";
import type { ReadinessStatus } from "@/types/platform";

export default function PlatformHeader() {
  const [readiness, setReadiness] = useState<ReadinessStatus | null>(null);
  const [probeError, setProbeError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchReadiness()
      .then((data) => {
        if (active) {
          setReadiness(data);
          setProbeError(null);
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setProbeError(error instanceof Error ? error.message : "Backend offline");
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const isReady = readiness?.status === "ready";

  return (
    <header className="mb-10 border-b border-slate-800 pb-8">
      <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="mb-2 text-xs font-semibold tracking-[0.22em] text-cyan-300 uppercase">
            MarketMind AI · Autonomous Market Intelligence Platform
          </p>
          <h1 className="text-4xl font-bold tracking-tight text-slate-50 sm:text-5xl">
            MarketMind Intelligence Workspace
          </h1>
          <p className="mt-3 max-w-2xl text-base text-slate-400 sm:text-lg">
            Knowledge-centric, feedback-driven market intelligence with structured intent
            modeling, multi-source signal acquisition, quantitative analytics, and evidence
            traceability.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-xs font-semibold ${
              isReady
                ? "border-emerald-400/30 bg-emerald-400/10 text-emerald-200"
                : "border-amber-400/30 bg-amber-400/10 text-amber-200"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${isReady ? "bg-emerald-400" : "bg-amber-400"}`}
            />
            {readiness
              ? `API ${readiness.status.toUpperCase()} · v${readiness.version}`
              : probeError
                ? "API Offline"
                : "Checking API…"}
          </span>

          {readiness && (
            <>
              <span className="rounded-full border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-300">
                DB: {readiness.database_backend}
              </span>
              <span className="rounded-full border border-cyan-400/30 bg-cyan-400/10 px-3 py-1.5 text-xs font-medium text-cyan-200">
                {readiness.mock_mode ? "Mock Mode Ready" : "Live Providers Active"}
              </span>
            </>
          )}
        </div>
      </div>

      <nav className="mt-6 flex flex-wrap gap-2 text-xs font-medium text-slate-400" aria-label="Platform modules">
        {[
          { label: "Phase 1 · Foundation", active: true },
          { label: "Phase 2 · Intent & Decision", active: true },
          { label: "Phase 3 · Signal Pipeline", active: true },
          { label: "Phase 4 · Knowledge Graph", active: true },
          { label: "Phase 5 · Analytics & Trends", active: true },
          { label: "Phase 6 · Autonomous Loop", active: true },
          { label: "Phase 7 · Strategic Decisions", active: true },
          { label: "Phase 8 · Intelligence Dashboard", active: true },
          { label: "Phase 9 · Report Export", active: true },
          { label: "Phase 10 · Production Ready", active: true },
        ].map((item) => (
          <span
            key={item.label}
            className={`rounded-lg border px-3 py-1.5 ${
              item.active
                ? "border-cyan-400/40 bg-cyan-400/10 text-cyan-200"
                : "border-slate-800 bg-slate-900/60 text-slate-500"
            }`}
          >
            {item.label}
          </span>
        ))}
      </nav>
    </header>
  );
}

