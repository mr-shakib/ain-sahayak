"use client";

/**
 * Renders the full structured response from /v1/ask.
 *
 * Why "use client"?
 * This component uses useState for the feedback widget.
 * Any component with interactivity (event handlers, state) must be a Client Component.
 * Components without those things can stay as Server Components (no directive needed).
 */

import { useState } from "react";
import type { LegalQueryResponse } from "@/types/api";
import { submitFeedback } from "@/lib/api";
import ConfidenceBar from "./ConfidenceBar";
import UrgencyBadge from "./UrgencyBadge";

const categoryLabels: Record<string, string> = {
  criminal: "Criminal Law",
  labour: "Labour Law",
  cyber: "Cyber Law",
  constitutional: "Constitutional Law",
  civil: "Civil Law",
  other: "General Law",
};

export default function LegalResult({ result }: { result: LegalQueryResponse }) {
  const [rating, setRating] = useState<number | null>(null);
  const [feedbackSent, setFeedbackSent] = useState(false);

  async function handleRating(stars: number) {
    setRating(stars);
    await submitFeedback(result.query_id, stars);
    setFeedbackSent(true);
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header strip */}
      <div className="bg-blue-50 border border-blue-200 rounded-xl p-4 flex flex-wrap gap-4 items-start justify-between">
        <div>
          <p className="text-xs text-blue-500 font-semibold uppercase tracking-wide mb-1">
            Summary
          </p>
          <p className="text-blue-900 font-medium">{result.incident_summary}</p>
        </div>
        <div className="flex gap-2 flex-wrap">
          <span className="bg-blue-100 text-blue-700 text-xs font-medium px-3 py-1 rounded-full border border-blue-200">
            {categoryLabels[result.detected_category] ?? result.detected_category}
          </span>
          <span className="bg-gray-100 text-gray-600 text-xs font-medium px-3 py-1 rounded-full border border-gray-200">
            {result.detected_language === "bn" ? "Bengali" : "English"}
          </span>
        </div>
      </div>

      {/* Explanation */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Legal Analysis
        </h2>
        <div className="prose prose-sm max-w-none text-gray-800 whitespace-pre-line leading-relaxed">
          {result.explanation}
        </div>
      </div>

      {/* Legal Actions */}
      {result.legal_actions.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
            Recommended Actions
          </h2>
          <ol className="space-y-3">
            {result.legal_actions.map((action, i) => (
              <li
                key={i}
                className="flex gap-3 bg-white border border-gray-200 rounded-lg p-4 shadow-sm"
              >
                <span className="flex-shrink-0 w-7 h-7 rounded-full bg-blue-600 text-white text-sm font-bold flex items-center justify-center">
                  {i + 1}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="font-semibold text-gray-900 text-sm">
                      {action.action}
                    </span>
                    <UrgencyBadge urgency={action.urgency} />
                  </div>
                  <p className="text-gray-600 text-sm">{action.description}</p>
                </div>
              </li>
            ))}
          </ol>
        </div>
      )}

      {/* Cited Law Sections */}
      {result.relevant_laws.length > 0 && (
        <div>
          <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">
            Referenced Law Sections
          </h2>
          <div className="space-y-2">
            {result.relevant_laws.map((law, i) => (
              <details
                key={i}
                className="bg-gray-50 border border-gray-200 rounded-lg group"
              >
                <summary className="flex items-center justify-between px-4 py-3 cursor-pointer list-none">
                  <div>
                    <span className="font-medium text-gray-900 text-sm">
                      {law.law_name}
                    </span>
                    <span className="text-gray-500 text-sm">
                      {" "}
                      — Section {law.section}
                      {law.title !== law.section ? `: ${law.title}` : ""}
                    </span>
                  </div>
                  <span className="text-xs text-gray-400 ml-2 flex-shrink-0">
                    {Math.round(law.relevance_score * 100)}% match
                  </span>
                </summary>
                <p className="px-4 pb-3 text-sm text-gray-600 border-t border-gray-200 pt-2 leading-relaxed">
                  {law.text_snippet}
                </p>
              </details>
            ))}
          </div>
        </div>
      )}

      {/* Confidence */}
      <div>
        <h2 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Confidence
        </h2>
        <ConfidenceBar score={result.confidence_score} />
        <p className="text-xs text-gray-400 mt-1">
          Based on relevance of retrieved law sections to your situation.
        </p>
      </div>

      {/* Disclaimer */}
      <div className="bg-amber-50 border border-amber-200 rounded-lg p-3">
        <p className="text-xs text-amber-800">{result.disclaimer}</p>
      </div>

      {/* Feedback */}
      <div className="border-t border-gray-100 pt-4">
        <p className="text-sm text-gray-500 mb-2">Was this helpful?</p>
        {feedbackSent ? (
          <p className="text-sm text-green-600 font-medium">
            Thank you for your feedback!
          </p>
        ) : (
          <div className="flex gap-1">
            {[1, 2, 3, 4, 5].map((star) => (
              <button
                key={star}
                onClick={() => handleRating(star)}
                className={`text-2xl transition-transform hover:scale-110 ${
                  rating !== null && star <= rating
                    ? "text-yellow-400"
                    : "text-gray-300 hover:text-yellow-300"
                }`}
              >
                ★
              </button>
            ))}
          </div>
        )}
        <p className="text-xs text-gray-400 mt-1">
          Query ID: {result.query_id} · {result.processing_time_ms}ms
        </p>
      </div>
    </div>
  );
}
