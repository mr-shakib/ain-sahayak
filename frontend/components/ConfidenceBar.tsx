/**
 * Visual confidence score bar (0.0 → 1.0).
 * Colour shifts from red → yellow → green based on score.
 */

export default function ConfidenceBar({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const colour =
    pct >= 75 ? "bg-green-500" : pct >= 50 ? "bg-yellow-500" : "bg-red-500";

  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 bg-gray-200 rounded-full h-2">
        <div
          className={`${colour} h-2 rounded-full transition-all`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="text-sm font-medium text-gray-600 w-10 text-right">
        {pct}%
      </span>
    </div>
  );
}
