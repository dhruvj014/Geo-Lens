import type { SearchMetrics } from "../types";

interface Props {
  metrics: SearchMetrics | null;
}

function Stat({ label, value, unit }: { label: string; value: string | number; unit?: string }) {
  return (
    <div className="text-center">
      <div className="text-base font-bold text-gray-900 dark:text-gray-100">
        {value}
        {unit && <span className="text-xs font-normal text-gray-400 ml-0.5">{unit}</span>}
      </div>
      <div className="text-[10px] text-gray-400 dark:text-gray-500 uppercase tracking-wide">{label}</div>
    </div>
  );
}

export function MetricsPanel({ metrics }: Props) {
  if (!metrics) return null;

  return (
    <div className="flex items-center justify-between px-4 py-2.5 bg-white dark:bg-gray-900 border border-gray-100 dark:border-gray-800 rounded-lg">
      <div className="flex items-center gap-5">
        <Stat label="Total" value={metrics.total_ms.toFixed(0)} unit="ms" />
        <div className="w-px h-6 bg-gray-100 dark:bg-gray-800" />
        <Stat label="Embed" value={metrics.embedding_ms.toFixed(0)} unit="ms" />
        <Stat label="Retrieve" value={metrics.retrieval_ms.toFixed(0)} unit="ms" />
        <Stat label="Rank" value={metrics.ranking_ms.toFixed(0)} unit="ms" />
      </div>
      <div className="flex items-center gap-5">
        <Stat label="Candidates" value={metrics.total_candidates} />
        <Stat label="Returned" value={metrics.results_returned} />
        <div
          className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
            metrics.cache_hit
              ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-400"
              : "bg-gray-100 text-gray-500 dark:bg-gray-800 dark:text-gray-400"
          }`}
        >
          {metrics.cache_hit ? "CACHE HIT" : "CACHE MISS"}
        </div>
      </div>
    </div>
  );
}
