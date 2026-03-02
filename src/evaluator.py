"""
Core orchestrator: evaluate_idea() scores an idea using a single LLM call.
Returns numeric scores only — no feedback, no reasons.
"""

import time
from datetime import datetime
from typing import Literal

from src.score_prompts import build_score_messages
from src.llm_client import call_llm
from src.utils import parse_json_response


def evaluate_idea(
    idea: dict,
    model: str,
    mode: Literal["score", "score_and_feedback"] = "score",
    api_key: str | None = None,
) -> dict:
    """
    Evaluate a student innovation idea.

    Args:
        idea: Dict with keys "cid", "problem", "solution"
        model: LLM model name (e.g. "gemini-2.5-flash")
        mode: Ignored — scores only are returned.
        api_key: Optional API key override

    Returns:
        Result dict with scores and error info.
    """
    cid = str(idea.get("cid", ""))
    problem = str(idea.get("problem", ""))
    solution = str(idea.get("solution", ""))
    timestamp = datetime.now().isoformat()

    result = {
        "metadata": {
            "cid": cid,
            "model": model,
            "timestamp": timestamp,
            "total_tokens": 0,
            "total_cost_usd": 0.0,
            "total_time_seconds": 0.0,
        },
        "input": {
            "problem": problem,
            "solution": solution,
        },
        "scores": {},
        "scores_usage": None,
        "error": None,
    }

    try:
        # Score the idea
        score_messages = build_score_messages(problem, solution)
        max_score_tokens = 15000 if "gemini" in model.lower() else 500

        start = time.time()
        score_response, score_usage = call_llm(
            model, score_messages, max_tokens=max_score_tokens, api_key=api_key
        )
        score_time = time.time() - start

        # Parse scores JSON
        score_data = parse_json_response(score_response)

        # Extract scores (handle both capitalized and lowercase keys)
        scores = {}
        for param in ["Novelty", "Usefulness", "Feasibility", "Scalability", "Sustainability"]:
            param_data = score_data.get(param, {})
            raw_score = param_data.get("score") if isinstance(param_data, dict) else param_data

            try:
                score_val = float(raw_score) if raw_score is not None else None
            except (ValueError, TypeError):
                score_val = None

            scores[param.lower()] = {"score": score_val}

        result["scores"] = scores
        result["scores_usage"] = {
            "prompt_tokens": score_usage["prompt_tokens"],
            "completion_tokens": score_usage["completion_tokens"],
            "total_tokens": score_usage["total_tokens"],
            "total_cost": score_usage["total_cost"],
            "response_time_seconds": score_time,
        }

        result["metadata"]["total_tokens"] = score_usage["total_tokens"]
        result["metadata"]["total_cost_usd"] = score_usage["total_cost"]
        result["metadata"]["total_time_seconds"] = score_time

    except Exception as e:
        result["error"] = str(e)

    return result
