/**
 * TypeScript types mirroring the Python Pydantic models in src/models/
 *
 * Why do this? TypeScript gives us compile-time type checking in the frontend.
 * If the backend response changes shape, TypeScript will flag every place
 * we're accessing a field that no longer exists.
 */

export interface RelevantLaw {
  law_name: string;
  section: string;
  title: string;
  relevance_score: number;
  text_snippet: string;
}

export interface LegalAction {
  action: string;
  description: string;
  urgency: "immediate" | "medium" | "low";
}

export interface LegalQueryResponse {
  query_id: string;
  incident_summary: string;
  detected_language: "en" | "bn";
  detected_category:
    | "criminal"
    | "labour"
    | "cyber"
    | "constitutional"
    | "civil"
    | "other";
  relevant_laws: RelevantLaw[];
  explanation: string;
  legal_actions: LegalAction[];
  sources: string[];
  confidence_score: number;
  disclaimer: string;
  processing_time_ms: number;
  timestamp: string;
}

export interface LegalQueryRequest {
  incident: string;
  max_results?: number;
}

export interface ApiError {
  detail: {
    error_code: string;
    message: string;
  };
}
