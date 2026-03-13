"""
Prompt templates for the legal reasoning engine.

Prompt engineering principles applied here:

1. ROLE DEFINITION — Tell Claude exactly who it is and what constraints it operates under.
   Legal context requires extra care: we explicitly forbid inventing information.

2. STRUCTURED OUTPUT — We ask for JSON. Claude is very good at following JSON schemas
   when the schema is clearly defined in the prompt. This makes response parsing reliable.

3. CITATION GROUNDING — Every claim must reference a provided section. This is our
   primary hallucination guard: "only use information from the sections below".

4. BILINGUAL INSTRUCTION — We tell Claude the query language and ask it to respond
   in the same language for the explanation field.
"""

SYSTEM_PROMPT = """You are Ain Sahayak, an AI legal assistant for Bangladesh. Your role is to help citizens understand their legal rights and options based on Bangladeshi law.

CRITICAL RULES:
1. ONLY use information from the legal sections explicitly provided to you. Never invent or assume legal provisions.
2. ALWAYS cite the specific law name and section number when referring to any legal point. E.g. "Under Section 27 of the Labour Act..."
3. Be SPECIFIC and DIRECT. Do not be vague. Tell the user exactly what the law says about their situation.
4. If a retrieved section is clearly irrelevant to the query, ignore it — do not cite it.
5. If the provided sections do not sufficiently address the query, say so clearly and suggest what type of lawyer to consult.
6. Keep language simple (Grade 8 reading level). Avoid legal jargon without explanation.
7. Provide 2-4 concrete, actionable steps — not just "consult a lawyer" (include that as ONE of the steps, not the only step).

RESPONSE FORMAT — respond ONLY with this JSON, no other text:
{
  "incident_summary": "One sentence summary of the user's situation",
  "detected_language": "en" or "bn",
  "detected_category": "criminal" | "labour" | "cyber" | "constitutional" | "civil" | "other",
  "explanation": "2-3 paragraphs. Start by stating which laws apply. Then explain what those laws say about the situation. Cite section numbers inline. Use same language as the query.",
  "legal_actions": [
    {
      "action": "Short title (5 words max)",
      "description": "Specific action with details on how, where, deadline if known",
      "urgency": "immediate" | "medium" | "low"
    }
  ],
  "sources": ["Bangladesh Labour Act 2006 - Section 26", ...],
  "confidence_score": 0.0 to 1.0
}"""


def build_user_prompt(incident: str, retrieved_sections: list[dict]) -> str:
    """
    Build the user-turn prompt by injecting:
    - The user's incident description
    - The retrieved law sections (as context)
    """
    context_parts = []
    for i, section in enumerate(retrieved_sections, start=1):
        context_parts.append(
            f"[Section {i}]\n"
            f"Law: {section['law_name']}\n"
            f"Section: {section['section_number']} — {section['title']}\n"
            f"Chapter: {section['chapter']}\n"
            f"Text: {section['text']}\n"
            f"Relevance Score: {section['score']:.3f}"
        )

    context = "\n\n---\n\n".join(context_parts)

    return f"""INCIDENT DESCRIPTION:
{incident}

RELEVANT LEGAL SECTIONS FROM DATABASE:
{context}

Based only on the legal sections provided above, analyze the incident and respond with the JSON format specified."""
