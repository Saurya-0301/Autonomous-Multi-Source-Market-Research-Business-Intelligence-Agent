import SessionWorkspace from "@/components/session-workspace";

export default function Home() {
  return (
    <main className="min-h-screen bg-slate-950 px-6 py-10 text-slate-100 sm:px-10">
      <div className="mx-auto max-w-6xl">
        <header className="mb-12 flex flex-col gap-6 border-b border-slate-800 pb-8 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="mb-3 text-sm font-semibold tracking-[0.2em] text-cyan-300">
              EVIDENCE-FIRST INTELLIGENCE
            </p>
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl">
              Research Control Room
            </h1>
            <p className="mt-4 max-w-2xl text-lg text-slate-400">
              Autonomous multi-source market research with persistent evidence,
              verification, and recoverable workflows.
            </p>
          </div>
          <div className="rounded-full border border-amber-400/30 bg-amber-400/10 px-4 py-2 text-sm font-medium text-amber-200">
            Day 4 · Evidence and reports
          </div>
        </header>

        <section className="grid gap-4 md:grid-cols-3" aria-label="System status">
          <StatusCard label="Research task" value="Indian EV market" detail="Demo topic queued" />
          <StatusCard label="Workflow" value="Adaptive research" detail="Planning, retries, audit" />
          <StatusCard label="Evidence store" value="SQLite active" detail="Plans, sources, and reports persist" />
        </section>

        <section className="mt-10 rounded-2xl border border-slate-800 bg-slate-900/60 p-6 sm:p-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-xl font-semibold">Agent workflow</h2>
              <p className="mt-1 text-slate-400">
                Each stage will leave a durable, inspectable record rather than an opaque final answer.
              </p>
            </div>
            <span className="w-fit rounded-md bg-cyan-400/10 px-3 py-1 text-sm text-cyan-200">MVP path</span>
          </div>
          <ol className="mt-7 grid gap-3 md:grid-cols-6">
            {["Planner", "Researcher", "Manager", "Auditor", "Recovery", "Report"].map(
              (agent, index) => (
                <li key={agent} className="rounded-xl border border-slate-800 bg-slate-950 p-4">
                  <span className="text-xs font-bold text-cyan-300">0{index + 1}</span>
                  <p className="mt-2 font-medium">{agent}</p>
                  <p className="mt-1 text-xs text-slate-500">Inspectable</p>
                </li>
              ),
            )}
          </ol>
        </section>

        <SessionWorkspace />

        <p className="mt-8 text-sm text-slate-500">
          Backend contracts: <code className="text-slate-300">GET /api/v1/health</code>, <code className="text-slate-300">POST /api/v1/research-sessions</code>, and cited DOCX report export.
        </p>
      </div>
    </main>
  );
}

function StatusCard({ label, value, detail }: { label: string; value: string; detail: string }) {
  return (
    <article className="rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-lg shadow-slate-950/20">
      <p className="text-sm text-slate-400">{label}</p>
      <p className="mt-2 text-xl font-semibold">{value}</p>
      <p className="mt-2 text-sm text-cyan-200">{detail}</p>
    </article>
  );
}
