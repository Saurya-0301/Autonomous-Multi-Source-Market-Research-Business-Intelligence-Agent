"use client";

import { FormEvent, useState } from "react";
import { isClickableExternalUrl } from "@/lib/url";
import { searchSemanticKnowledge } from "@/services/research-api";
import type {
  KnowledgeGraphSnapshot,
  SemanticSearchResponse,
  SessionClaimsResponse,
  SessionSignalsResponse,
} from "@/types/research";

type Props = {
  sessionId: string;
  hasSources: boolean;
  building: boolean;
  claims: SessionClaimsResponse | null;
  graph: KnowledgeGraphSnapshot | null;
  signals: SessionSignalsResponse | null;
  onBuildKnowledge: () => Promise<void>;
};

export default function KnowledgeExplorerPanel({
  sessionId,
  hasSources,
  building,
  claims,
  graph,
  signals,
  onBuildKnowledge,
}: Props) {
  const [searchQuery, setSearchQuery] = useState("");
  const [crossSession, setCrossSession] = useState(true);
  const [searchResult, setSearchResult] = useState<SemanticSearchResponse | null>(null);
  const [searching, setSearching] = useState(false);

  async function handleSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!searchQuery.trim()) return;
    setSearching(true);
    try {
      const result = await searchSemanticKnowledge(
        searchQuery.trim(),
        crossSession ? undefined : sessionId
      );
      setSearchResult(result);
    } finally {
      setSearching(false);
    }
  }

  return (
    <div className="mt-6 space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-xs font-semibold tracking-[0.18em] text-violet-300 uppercase">
              Layer 6 · Unified Market Knowledge Layer
            </p>
            <h3 className="mt-1 text-xl font-semibold text-slate-50">
              Knowledge Graph, Claims & Semantic Memory
            </h3>
            <p className="mt-1 text-xs text-slate-400">
              Extract structured claims, entity relationships, and market signals, and search across
              sessions.
            </p>
          </div>
          <button
            type="button"
            disabled={!hasSources || building}
            onClick={() => void onBuildKnowledge()}
            className="rounded-xl border border-violet-400/40 bg-violet-400/15 px-4 py-2 text-xs font-semibold text-violet-200 transition hover:bg-violet-400/25 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {building ? "Extracting & Indexing…" : "Build Knowledge Graph & Claims"}
          </button>
        </div>

        <div className="mt-5 grid gap-5 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-semibold text-slate-100">Knowledge Graph</h4>
              <span className="text-xs text-violet-200">
                {graph ? `${graph.node_count} nodes · ${graph.edge_count} edges` : "Not built"}
              </span>
            </div>
            {graph && graph.nodes.length > 0 ? (
              <div className="mt-3 space-y-3">
                <div className="flex flex-wrap gap-1.5">
                  {graph.nodes.map((node) => (
                    <span
                      key={node.id}
                      className="rounded-md border border-slate-700 bg-slate-900 px-2 py-1 text-[11px] text-slate-200"
                    >
                      <strong className="text-cyan-300">{node.entity_type}:</strong>{" "}
                      {node.canonical_name} ({node.mention_count})
                    </span>
                  ))}
                </div>
                <div className="max-h-44 space-y-1.5 overflow-y-auto pr-1 text-xs">
                  {graph.edges.map((edge) => (
                    <p
                      key={edge.id}
                      className="rounded border border-slate-800 bg-slate-900/60 px-2.5 py-1.5 text-slate-300"
                    >
                      <span className="text-slate-100">{edge.source_name}</span>{" "}
                      <span className="text-violet-300">—[{edge.relation_type}]→</span>{" "}
                      <span className="text-slate-100">{edge.target_name}</span>
                    </p>
                  ))}
                </div>
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-500">
                Acquire sources, then build the knowledge layer to inspect entity relationships.
              </p>
            )}
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950 p-4">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-semibold text-slate-100">Detected Market Signals</h4>
              <span className="text-xs text-emerald-200">
                {signals ? `${signals.total} signals` : "0 signals"}
              </span>
            </div>
            {signals && signals.items.length > 0 ? (
              <div className="mt-3 max-h-56 space-y-2 overflow-y-auto pr-1 text-xs">
                {signals.items.map((sig) => (
                  <div
                    key={sig.id}
                    className="rounded-lg border border-slate-800 bg-slate-900/50 p-2.5"
                  >
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="font-semibold text-cyan-200">
                        {sig.signal_type} · {sig.topic}
                      </span>
                      <span className="text-slate-400">
                        {sig.sentiment} · strength {Math.round(sig.signal_strength * 100)}%
                      </span>
                    </div>
                    <p className="mt-1 text-slate-300">{sig.summary}</p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-500">No market signals indexed yet.</p>
            )}
          </div>
        </div>

        <div className="mt-5 rounded-xl border border-slate-800 bg-slate-950 p-4">
          <div className="flex items-center justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Extracted Claims & Evidence</h4>
            <span className="text-xs text-cyan-200">{claims ? `${claims.total} claims` : "0 claims"}</span>
          </div>
          {claims && claims.items.length > 0 ? (
            <div className="mt-3 max-h-60 space-y-2.5 overflow-y-auto pr-1 text-xs">
              {claims.items.map((claim) => (
                <div key={claim.id} className="rounded-lg border border-slate-800 p-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-semibold text-cyan-300">
                      {claim.metric_key} · {claim.claim_kind}
                      {claim.numeric_value !== null ? ` (${claim.numeric_value} ${claim.unit ?? ""})` : ""}
                      {claim.period ? ` · ${claim.period}` : ""}
                    </span>
                    <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200">
                      {claim.verification_status} · conf {Math.round(claim.confidence_score * 100)}%
                    </span>
                  </div>
                  <p className="mt-1 text-slate-200">{claim.claim_text}</p>
                  {claim.evidence[0] && (
                    <p className="mt-1 text-[11px] text-slate-400">
                      Source: {claim.evidence[0].source_title} (
                      {isClickableExternalUrl(
                        claim.evidence[0].source_url,
                        claim.evidence[0].is_mock
                      ) ? (
                        <a
                          href={claim.evidence[0].source_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-cyan-300 underline-offset-2 hover:text-cyan-200 hover:underline"
                        >
                          {claim.evidence[0].source_url} ↗
                        </a>
                      ) : (
                        claim.evidence[0].source_url
                      )}
                      )
                    </p>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">No numeric claims extracted yet.</p>
          )}
        </div>

        <form className="mt-5 rounded-xl border border-slate-800 bg-slate-950 p-4" onSubmit={handleSearch}>
          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <h4 className="text-sm font-semibold text-slate-100">Semantic Vector Retrieval</h4>
            <label className="flex items-center gap-2 text-xs text-slate-400">
              <input
                type="checkbox"
                checked={crossSession}
                onChange={(e) => setCrossSession(e.target.checked)}
              />
              Search across all historical sessions
            </label>
          </div>
          <div className="mt-3 flex flex-col gap-2 sm:flex-row">
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search semantic knowledge (e.g. regulatory incentive adoption growth)"
              className="flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-xs text-slate-100 outline-none focus:border-violet-400"
            />
            <button
              type="submit"
              disabled={searching}
              className="rounded-lg bg-violet-400/20 px-4 py-2 text-xs font-semibold text-violet-200 hover:bg-violet-400/30 disabled:opacity-50"
            >
              {searching ? "Searching…" : "Semantic Search"}
            </button>
          </div>
          {searchResult && (
            <div className="mt-3 space-y-2 text-xs">
              <p className="text-slate-400">
                {searchResult.total_hits} hit(s) via <code className="text-violet-200">{searchResult.backend}</code>
              </p>
              {searchResult.hits.map((hit) => (
                <div key={hit.chunk_id} className="rounded border border-slate-800 bg-slate-900/50 p-2.5">
                  <p className="text-[11px] font-semibold text-emerald-200">
                    {hit.chunk_type} · cosine {hit.score}
                  </p>
                  <p className="mt-1 text-slate-300">{hit.text_content.slice(0, 260)}</p>
                </div>
              ))}
            </div>
          )}
        </form>
      </div>
    </div>
  );
}

