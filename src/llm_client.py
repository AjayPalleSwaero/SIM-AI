"""
LLM API abstraction layer for OpenAI and Gemini.
Routes calls to the correct provider based on model name.
"""

import os
from dotenv import load_dotenv

# Load environment variables from config/.env
load_dotenv("config/.env")

# LLM SDK imports
try:
    from openai import OpenAI as OpenAIClient
except ImportError:
    OpenAIClient = None

try:
    import google.generativeai as genai
except ImportError:
    genai = None


def _detect_provider(model: str) -> str:
    """Detect LLM provider from model name."""
    if "gpt" in model.lower():
        return "openai"
    elif "gemini" in model.lower():
        return "gemini"
    else:
        raise ValueError(f"Unsupported model: {model}")


def _get_api_key(provider: str, api_key: str | None = None) -> str:
    """Get API key from argument or environment."""
    if api_key:
        return api_key
    if provider == "openai":
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY missing")
        return key
    elif provider == "gemini":
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY missing")
        return key
    else:
        raise ValueError(f"Unknown provider: {provider}")


def _call_openai(api_key: str, model: str, messages: list, max_tokens: int = 500) -> tuple[str, dict]:
    """Call OpenAI API and return response with usage metrics."""
    if OpenAIClient is None:
        raise RuntimeError("openai SDK not installed")

    client = OpenAIClient(api_key=api_key)

    try:
        if "gpt-5" in model.lower():
            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                max_completion_tokens=max_tokens
            )
        else:
            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.0,
                max_tokens=max_tokens
            )

        usage = resp.usage
        usage_data = {
            "prompt_tokens": usage.prompt_tokens if usage else 0,
            "completion_tokens": usage.completion_tokens if usage else 0,
            "total_tokens": usage.total_tokens if usage else 0,
            "total_cost": getattr(usage, 'total_cost', 0.0) if usage else 0.0
        }

        return resp.choices[0].message.content.strip(), usage_data

    except Exception as e:
        raise RuntimeError(f"OpenAI API error: {str(e)}")


def _call_gemini(api_key: str, model: str, messages: list, max_tokens: int = 500) -> tuple[str, dict]:
    """Call Gemini API and return response with usage metrics."""
    if genai is None:
        raise RuntimeError("google-generativeai SDK not installed")

    genai.configure(api_key=api_key)
    m = genai.GenerativeModel(model)

    # Convert messages to single prompt
    prompt_parts = []
    for msg in messages:
        role = msg["role"].upper()
        content = msg["content"]
        prompt_parts.append(f"{role}:\n{content}")

    prompt = "\n\n".join(prompt_parts) + "\n\nReturn ONLY a valid JSON object as specified."

    try:
        resp = m.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.0,
                max_output_tokens=max_tokens
            )
        )

        # Extract text from response
        raw = ""
        try:
            if getattr(resp, "text", None):
                raw = resp.text.strip()
        except Exception:
            pass

        if not raw:
            parts = []
            for c in (getattr(resp, "candidates", []) or []):
                content = getattr(c, "content", None)
                if content and getattr(content, "parts", None):
                    for p in content.parts:
                        t = getattr(p, "text", None)
                        if t:
                            parts.append(t)
            raw = "\n".join(parts).strip()

        if not raw:
            raise RuntimeError("Gemini returned empty response")

        # Extract usage data from API response
        usage = getattr(resp, 'usage_metadata', None)
        usage_data = {
            "prompt_tokens": usage.prompt_token_count if usage else 0,
            "completion_tokens": usage.candidates_token_count if usage else 0,
            "total_tokens": usage.total_token_count if usage else 0,
            "total_cost": 0.0  # Gemini doesn't provide cost in response
        }

        return raw, usage_data

    except Exception as e:
        raise RuntimeError(f"Gemini API error: {str(e)}")


def call_llm(model: str, messages: list, max_tokens: int = 500,
             api_key: str | None = None) -> tuple[str, dict]:
    """
    Call an LLM and return (response_text, usage_dict).

    Args:
        model: Model name (e.g. "gpt-4o-mini", "gpt-5", "gemini-2.5-flash")
        messages: List of message dicts with role/content
        max_tokens: Maximum tokens for the response
        api_key: Optional API key override

    Returns:
        Tuple of (response_text, usage_dict) where usage_dict has:
        prompt_tokens, completion_tokens, total_tokens, total_cost
    """
    provider = _detect_provider(model)
    key = _get_api_key(provider, api_key)

    # Handle GPT-5 model mapping
    actual_model = model
    if model == "gpt-5":
        actual_model = "gpt-5-chat-latest"

    if provider == "openai":
        return _call_openai(key, actual_model, messages, max_tokens)
    else:
        return _call_gemini(key, actual_model, messages, max_tokens)
