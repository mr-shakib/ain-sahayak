"""
Thin wrapper around the Groq API.

Why Groq instead of Anthropic?
Groq runs open-source models (Llama 3.3, Mixtral) on custom LPU hardware,
giving extremely low latency — often 5-10x faster than standard GPU inference.
For a legal assistant where response time matters, this is a significant advantage.

Model choice: llama-3.3-70b-versatile
- 70B parameters: strong reasoning for legal analysis
- 128K context window: fits multiple law sections comfortably
- "versatile" variant: optimized for instruction following
"""

from groq import Groq
from loguru import logger

from src.config import settings


def call_llm(system_prompt: str, user_prompt: str) -> str:
    """
    Send a prompt to Groq and return the text response.

    Uses:
    - temperature=0.1: near-deterministic for legal accuracy
    - max_tokens=2000: enough for a full structured JSON response
    """
    client = Groq(api_key=settings.groq_api_key)

    logger.debug(f"Calling Groq ({settings.groq_model})...")

    response = client.chat.completions.create(
        model=settings.groq_model,
        max_tokens=2000,
        temperature=0.1,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    result = response.choices[0].message.content
    usage = response.usage
    logger.debug(
        f"Groq responded ({len(result)} chars, "
        f"usage: {usage.prompt_tokens} in / {usage.completion_tokens} out)"
    )

    return result
