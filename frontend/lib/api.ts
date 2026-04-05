/**
 * API client for the Ain Sahayak FastAPI backend.
 *
 * NEXT_PUBLIC_API_URL is read from the environment.
 * - Development: set in .env.local → http://localhost:8000
 * - Production:  set in deployment env → https://api.ainsahayak.com
 *
 * The NEXT_PUBLIC_ prefix is required for Next.js to expose
 * the variable to the browser bundle (client-side code).
 * Variables without this prefix are server-only.
 */

import type { ApiError, LegalQueryRequest, LegalQueryResponse } from "@/types/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export async function askLegalQuestion(
  request: LegalQueryRequest
): Promise<LegalQueryResponse> {
  const res = await fetch(`${API_BASE}/v1/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!res.ok) {
    const err: ApiError = await res.json();
    throw new Error(err.detail?.message ?? `Request failed: ${res.status}`);
  }

  return res.json();
}

export async function submitFeedback(
  queryId: string,
  rating: number,
  feedback?: string
): Promise<void> {
  await fetch(`${API_BASE}/v1/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query_id: queryId, rating, feedback }),
  });
}
