import PlatformHeader from "@/components/platform-header";
import ResearchIntakeWorkspace from "@/components/research/research-intake-workspace";
import SessionWorkspace from "@/components/session-workspace";

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-950 px-6 py-10 text-slate-100 sm:px-10">
      <div className="mx-auto max-w-6xl">
        <PlatformHeader />

        <section className="grid gap-4 md:grid-cols-4" aria-label="Platform status">
          <StatusCard
            label="Platform Status"
            value="10 / 10 Phases Verified"
            detail="End-to-end autonomous intelligence & observability ready"
          />
          <StatusCard
            label="Knowledge & Loop"
            value="Graph + Vector + Loop"
            detail="Multi-source evidence, confidence scoring & bounded replanning"
          />
          <StatusCard
            label="Report Export"
            value="16-Section DOCX & PDF"
            detail="Deterministic [S1]–[Sn] citations & epistemic labels"
          />
          <StatusCard
            label="API & Telemetry"
            value="/api/v1/health/metrics"
            detail="Readiness probes, rate limits, API auth & runtime metrics"
          />
        </section>

        <ResearchIntakeWorkspace />

        <details className="mt-10 rounded-2xl border border-slate-800 bg-slate-900/30 p-5">
          <summary className="cursor-pointer text-sm font-semibold text-slate-300">
            Legacy MVP Control Room (Day 1–4 Baseline)
          </summary>
          <SessionWorkspace />
        </details>

        <p className="mt-8 text-sm text-slate-500">
          MarketMind AI endpoints: <code className="text-slate-300">GET /api/v1/health/ready</code>,{" "}
          <code className="text-slate-300">POST /api/v1/research</code>,{" "}
          <code className="text-slate-300">GET /api/v1/research/&#123;id&#125;/status</code>, and{" "}
          <code className="text-slate-300">GET /api/v1/research/&#123;id&#125;/tasks</code>.
        </p>
      </div>
    </main>
  );
}

function StatusCard({ label, value, detail }: { label: string; value: string; detail: string }) {
  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900 p-5 shadow-lg shadow-slate-950/20">
      <p className="text-xs font-medium tracking-wider text-slate-400 uppercase">{label}</p>
      <p className="mt-2 text-lg font-semibold text-slate-100">{value}</p>
      <p className="mt-1.5 text-xs text-cyan-200/90">{detail}</p>
    </article>
  );
}
