"use client";

/**
 * The main query form.
 *
 * State machine:
 *   idle → loading → result
 *               └──→ error
 *
 * Why a state machine approach (not just isLoading boolean)?
 * With multiple states that affect the UI differently, using a single
 * "state" discriminated union makes the logic cleaner and prevents
 * impossible states (e.g., having both result and error at the same time).
 */

import { useState } from "react";
import type { LegalQueryResponse } from "@/types/api";
import { askLegalQuestion } from "@/lib/api";
import LegalResult from "./LegalResult";

type State =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "result"; data: LegalQueryResponse }
  | { status: "error"; message: string };

const EXAMPLES = [
  "My employer has not paid my salary for 3 months and ignores my calls.",
  "Someone is sending me threatening messages online and sharing my private photos.",
  "Police arrested me without showing any warrant or giving a reason.",
  "My landlord entered my house without permission and threatened to evict me.",
];

export default function QueryForm() {
  const [incident, setIncident] = useState("");
  const [state, setState] = useState<State>({ status: "idle" });

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!incident.trim() || incident.length < 10) return;

    setState({ status: "loading" });
    try {
      const data = await askLegalQuestion({ incident: incident.trim(), max_results: 5 });
      setState({ status: "result", data });
    } catch (err) {
      setState({
        status: "error",
        message: err instanceof Error ? err.message : "Something went wrong.",
      });
    }
  }

  function handleReset() {
    setState({ status: "idle" });
    setIncident("");
  }

  return (
    <div className="w-full max-w-2xl mx-auto">
      {/* Show form when idle or on error */}
      {(state.status === "idle" || state.status === "error") && (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="incident"
              className="block text-sm font-medium text-gray-700 mb-1"
            >
              Describe your situation
            </label>
            <textarea
              id="incident"
              value={incident}
              onChange={(e) => setIncident(e.target.value)}
              placeholder="e.g. My employer fired me without notice and has not paid my last month's salary..."
              rows={5}
              maxLength={2000}
              className="w-full border border-gray-300 rounded-lg px-4 py-3 text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none text-sm"
            />
            <div className="flex justify-between mt-1">
              <span className="text-xs text-gray-400">Minimum 10 characters</span>
              <span className="text-xs text-gray-400">{incident.length}/2000</span>
            </div>
          </div>

          {state.status === "error" && (
            <div className="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-sm text-red-700">
              {state.message}
            </div>
          )}

          <button
            type="submit"
            disabled={incident.trim().length < 10}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-semibold py-3 px-6 rounded-lg transition-colors text-sm"
          >
            Analyze My Situation
          </button>

          {/* Example queries */}
          <div>
            <p className="text-xs text-gray-400 mb-2">Try an example:</p>
            <div className="flex flex-col gap-1">
              {EXAMPLES.map((ex) => (
                <button
                  key={ex}
                  type="button"
                  onClick={() => setIncident(ex)}
                  className="text-left text-xs text-blue-600 hover:text-blue-800 hover:underline truncate"
                >
                  {ex}
                </button>
              ))}
            </div>
          </div>
        </form>
      )}

      {/* Loading state */}
      {state.status === "loading" && (
        <div className="flex flex-col items-center justify-center py-16 gap-4">
          <div className="w-10 h-10 border-4 border-blue-200 border-t-blue-600 rounded-full animate-spin" />
          <p className="text-gray-500 text-sm">
            Searching law sections and reasoning...
          </p>
        </div>
      )}

      {/* Result */}
      {state.status === "result" && (
        <div className="space-y-6">
          <button
            onClick={handleReset}
            className="text-sm text-blue-600 hover:text-blue-800 flex items-center gap-1"
          >
            ← Ask another question
          </button>
          <LegalResult result={state.data} />
        </div>
      )}
    </div>
  );
}
