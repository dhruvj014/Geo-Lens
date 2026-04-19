import type { VenueSearchResult } from "../types";
import { ResultCard } from "./ResultCard";

interface Props {
  results: VenueSearchResult[];
  selectedId: number | null;
  onSelect: (id: number) => void;
}

export function ResultList({ results, selectedId, onSelect }: Props) {
  if (results.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-gray-400 dark:text-gray-600 py-12">
        <svg className="w-12 h-12 mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
          />
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M15 11a3 3 0 11-6 0 3 3 0 016 0z" />
        </svg>
        <p className="text-sm font-medium">No results yet</p>
        <p className="text-xs mt-1">Try a semantic search above</p>
      </div>
    );
  }

  return (
    <div className="space-y-2 overflow-y-auto pr-1">
      {results.map((v, i) => (
        <ResultCard key={v.id} venue={v} rank={i + 1} selected={selectedId === v.id} onSelect={onSelect} />
      ))}
    </div>
  );
}
