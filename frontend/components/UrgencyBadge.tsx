/**
 * Colour-coded badge for legal action urgency levels.
 * "immediate" → red, "medium" → yellow, "low" → green
 */

type Urgency = "immediate" | "medium" | "low";

const styles: Record<Urgency, string> = {
  immediate: "bg-red-100 text-red-800 border border-red-200",
  medium: "bg-yellow-100 text-yellow-800 border border-yellow-200",
  low: "bg-green-100 text-green-800 border border-green-200",
};

const labels: Record<Urgency, string> = {
  immediate: "Act Now",
  medium: "Soon",
  low: "When Ready",
};

export default function UrgencyBadge({ urgency }: { urgency: Urgency }) {
  return (
    <span
      className={`inline-block px-2 py-0.5 rounded-full text-xs font-semibold ${styles[urgency]}`}
    >
      {labels[urgency]}
    </span>
  );
}
