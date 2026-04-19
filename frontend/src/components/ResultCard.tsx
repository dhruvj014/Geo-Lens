import type { VenueSearchResult } from "../types";

const CATEGORY_ICONS: Record<string, string> = {
  cafe: "\u2615",
  restaurant: "\uD83C\uDF7D\uFE0F",
  bar: "\uD83C\uDF7A",
  gym: "\uD83C\uDFCB\uFE0F",
  park: "\uD83C\uDF33",
  library: "\uD83D\uDCDA",
  coworking: "\uD83D\uDCBB",
  bookstore: "\uD83D\uDCD6",
  museum: "\uD83C\uDFDB\uFE0F",
  shopping: "\uD83D\uDED2",
};

interface Props {
  venue: VenueSearchResult;
  rank: number;
  selected: boolean;
  onSelect: (id: number) => void;
}

function ScoreBar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-[10px] text-gray-400 dark:text-gray-500 w-16 text-right">{label}</span>
      <div className="flex-1 h-1.5 bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden">
        <div className={`score-bar ${color}`} style={{ width: `${Math.max(value * 100, 2)}%` }} />
      </div>
      <span className="text-[10px] text-gray-500 dark:text-gray-400 w-8">{(value * 100).toFixed(0)}%</span>
    </div>
  );
}

export function ResultCard({ venue, rank, selected, onSelect }: Props) {
  const icon = CATEGORY_ICONS[venue.category] ?? "\uD83D\uDCCD";
  const priceStr = "$".repeat(venue.price_level);

  return (
    <div
      onClick={() => onSelect(venue.id)}
      className={`p-3 rounded-lg border cursor-pointer transition-all duration-150 ${
        selected
          ? "border-brand-400 bg-brand-50/50 dark:bg-brand-900/20 dark:border-brand-600 shadow-sm"
          : "border-gray-100 dark:border-gray-800 hover:border-gray-200 dark:hover:border-gray-700 bg-white dark:bg-gray-900"
      }`}
    >
      <div className="flex items-start gap-2.5">
        <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-gray-100 dark:bg-gray-800 flex items-center justify-center text-base">
          {icon}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-bold text-brand-600 dark:text-brand-400">#{rank}</span>
            <h3 className="text-sm font-semibold text-gray-900 dark:text-gray-100 truncate">{venue.name}</h3>
          </div>
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5 line-clamp-2">{venue.description}</p>
          <div className="flex items-center gap-3 mt-1.5 text-[11px] text-gray-400 dark:text-gray-500">
            <span>{venue.distance_km.toFixed(1)} km</span>
            <span className="text-amber-500">{"★".repeat(Math.round(venue.rating))}</span>
            <span>{priceStr}</span>
            <span className="capitalize">{venue.category}</span>
          </div>
        </div>
        <div className="flex-shrink-0 text-right">
          <div className="text-lg font-bold text-brand-600 dark:text-brand-400">{(venue.score * 100).toFixed(0)}</div>
          <div className="text-[10px] text-gray-400">score</div>
        </div>
      </div>

      {selected && (
        <div className="mt-2.5 pt-2.5 border-t border-gray-100 dark:border-gray-800 space-y-1">
          <ScoreBar label="Semantic" value={venue.semantic_score} color="bg-blue-500" />
          <ScoreBar label="Distance" value={venue.distance_score} color="bg-emerald-500" />
          <ScoreBar label="Preference" value={venue.preference_score} color="bg-violet-500" />
        </div>
      )}
    </div>
  );
}
