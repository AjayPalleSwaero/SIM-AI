"""
Shared utilities for SIM-AI evaluation pipeline.
JSON parsing, text cleaning, and score conversion helpers.
"""

import json
import re
import unicodedata
from typing import Optional, Union

import pandas as pd


def parse_json_response(response: str) -> dict:
    """Parse JSON from LLM API response, handling markdown code blocks."""
    response = response.strip()

    # Remove markdown code blocks if present
    if response.startswith("```json"):
        response = response[7:]
    elif response.startswith("```"):
        response = response[3:]

    if response.endswith("```"):
        response = response[:-3]

    response = response.strip()

    # Try direct JSON parse first
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        pass

    # Try to extract JSON object with regex (non-greedy)
    match = re.search(r"\{.*?\}\s*(?=\n|$)", response, flags=re.DOTALL)
    if not match:
        # Try greedy match as fallback
        match = re.search(r"\{.*\}", response, flags=re.DOTALL)

    if not match:
        raise ValueError("No JSON object found in response")

    json_str = match.group(0)

    # Try multiple parsing strategies
    parsing_attempts = [
        lambda x: json.loads(x),
        lambda x: json.loads(x.split('\n')[0]),
        lambda x: json.loads('\n'.join(x.split('\n')[:20])),
        lambda x: json.loads(
            re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', x).group(0)
            if re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', x) else x
        ),
    ]

    for attempt in parsing_attempts:
        try:
            return attempt(json_str)
        except (json.JSONDecodeError, AttributeError):
            continue

    raise ValueError(f"Failed to parse JSON after multiple attempts. Content: {json_str[:200]}...")


def clean_text(text: Union[str, object]) -> Union[str, object]:
    """
    Clean a single text input without changing meaning.
    Normalizes unicode, removes zero-width chars, collapses whitespace.
    """
    if pd.isna(text):
        return text

    s = str(text)

    # Normalize unicode (quotes, accents, etc.)
    s = unicodedata.normalize("NFKC", s)

    # Remove zero-width characters and special spacing chars
    s = re.sub(r'[\u200b-\u200f\u2028-\u202f\u205f-\u206f\ufeff]', '', s)

    # Collapse multiple whitespace to single space
    s = re.sub(r"\s+", " ", s)

    return s.strip()


def score_to_range_group(score: Optional[float]) -> tuple[str, str]:
    """Convert numerical score (1-10) to range string and performance group."""
    if score is None:
        return ("", "")
    try:
        s = float(score)
    except (ValueError, TypeError):
        return ("", "")

    # Clamp score to valid range
    s = max(1.0, min(10.0, s))

    # Calculate range bucket
    bucket = int((s - 1) // 2)
    start = 1 + bucket * 2
    end = start + 1
    rng = f"{start}-{end}"

    # Determine performance group
    if s < 7:
        grp = "Low"
    elif s < 9:
        grp = "Mid"
    else:
        grp = "High"

    return rng, grp


def range_to_group(range_str: str) -> str:
    """Convert range string (e.g., '1-2') to performance group (Low/Mid/High)."""
    if not range_str:
        return ""

    try:
        start_val = int(str(range_str).split('-')[0])
        if start_val < 7:
            return "Low"
        elif start_val < 9:
            return "Mid"
        else:
            return "High"
    except (ValueError, IndexError):
        return ""
