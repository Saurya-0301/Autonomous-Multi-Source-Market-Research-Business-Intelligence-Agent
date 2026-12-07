"""Unified JSON LLM client supporting Google Gemini, Groq, and OpenAI-compatible APIs."""

import httpx
from google import genai

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"


def resolve_provider(
    *,
    api_key: str | None,
    provider: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> tuple[str | None, str, str]:
    """Resolve effective (provider_name, base_url, model) including gsk_ Groq auto-detection."""
    if not api_key:
        return None, "", ""

    if provider == "groq" or api_key.startswith("gsk_"):
        effective_model = model if (model and not model.startswith("gemini")) else DEFAULT_GROQ_MODEL
        return "groq", (base_url or GROQ_BASE_URL), effective_model

    if provider == "openai_compatible" or base_url:
        effective_model = model if (model and not model.startswith("gemini")) else DEFAULT_GROQ_MODEL
        return "openai_compatible", (base_url or GROQ_BASE_URL), effective_model

    return "gemini", "", (model or "gemini-flash-lite-latest")


def generate_json_text(
    prompt: str,
    *,
    api_key: str,
    provider: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
    timeout_seconds: float = 30.0,
) -> tuple[str, str]:
    """Call the configured LLM provider and return (raw_json_text, provider_name)."""
    resolved_provider, resolved_base_url, resolved_model = resolve_provider(
        api_key=api_key,
        provider=provider,
        base_url=base_url,
        model=model,
    )
    if not resolved_provider:
        raise ValueError("No LLM API key configured.")

    if resolved_provider == "gemini":
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=resolved_model, contents=prompt)
        raw_text = (response.text or "").strip()
    else:
        endpoint = f"{resolved_base_url.rstrip('/')}/chat/completions"
        resp = httpx.post(
            endpoint,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": resolved_model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are MarketMind AI. Respond with valid JSON only, with no markdown fences or extra commentary.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.1,
            },
            timeout=timeout_seconds,
        )
        resp.raise_for_status()
        body = resp.json()
        choices = body.get("choices") or []
        if not choices:
            raise ValueError(f"{resolved_provider} returned no choices")
        raw_text = str(choices[0].get("message", {}).get("content", "")).strip()

    if raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
    return raw_text, resolved_provider

