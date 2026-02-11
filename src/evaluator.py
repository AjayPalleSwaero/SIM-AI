"""
Core orchestrator: evaluate_idea() scores an idea and optionally generates feedback.
Feedback always depends on scores (never "feedback only").
"""

import time
from datetime import datetime
from typing import Literal

from src.score_prompts import build_score_messages
from src.feedback_prompts import build_feedback_messages
from src.llm_client import call_llm
from src.utils import parse_json_response


def evaluate_idea(
    idea: dict,
    model: str,
    mode: Literal["score", "score_and_feedback"] = "score_and_feedback",
    api_key: str | None = None,
) -> dict:
    """
    Evaluate a student innovation idea.

    Args:
        idea: Dict with keys "cid", "problem", "solution"
        model: LLM model name (e.g. "gpt-4o-mini", "gpt-5", "gemini-2.5-flash")
        mode: "score" for scores only, "score_and_feedback" for scores + feedback
        api_key: Optional API key override

    Returns:
        Result dict with metadata, input, scores, feedback, usage, and error info.
    """
    cid = str(idea.get("cid", ""))
    problem = str(idea.get("problem", ""))
    solution = str(idea.get("solution", ""))
    timestamp = datetime.now().isoformat()

    result = {
        "metadata": {
            "cid": cid,
            "model": model,
            "mode": mode,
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
        "feedback": None,
        "feedback_usage": None,
        "error": None,
    }

    total_tokens = 0
    total_cost = 0.0
    total_time = 0.0

    try:
        # --- Step 1: Score the idea ---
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
            if isinstance(param_data, dict):
                raw_score = param_data.get("score")
                reason = param_data.get("reason", "")
            else:
                raw_score = param_data
                reason = ""

            try:
                score_val = float(raw_score) if raw_score is not None else None
            except (ValueError, TypeError):
                score_val = None

            scores[param.lower()] = {
                "score": score_val,
                "reason": str(reason).strip(),
            }

        result["scores"] = scores
        result["scores_usage"] = {
            "prompt_tokens": score_usage["prompt_tokens"],
            "completion_tokens": score_usage["completion_tokens"],
            "total_tokens": score_usage["total_tokens"],
            "total_cost": score_usage["total_cost"],
            "response_time_seconds": score_time,
        }

        total_tokens += score_usage["total_tokens"]
        total_cost += score_usage["total_cost"]
        total_time += score_time

        # --- Step 2: Generate feedback (if requested) ---
        if mode == "score_and_feedback":
            feedback_messages = build_feedback_messages(problem, solution, scores)
            max_fb_tokens = 8000 if "gemini" in model.lower() else 4000

            start = time.time()
            feedback_response, feedback_usage = call_llm(
                model, feedback_messages, max_tokens=max_fb_tokens, api_key=api_key
            )
            feedback_time = time.time() - start

            # Try to parse as JSON, fall back to raw text
            try:
                fb_data = parse_json_response(feedback_response)
                # Combine student_feedback and idea_feedback if present
                parts = []
                for key in ["student_feedback", "idea_feedback", "feedback"]:
                    val = fb_data.get(key, "")
                    if val:
                        parts.append(str(val).strip())
                result["feedback"] = "\n\n".join(parts) if parts else feedback_response.strip()
            except (ValueError, KeyError):
                result["feedback"] = feedback_response.strip()

            result["feedback_usage"] = {
                "prompt_tokens": feedback_usage["prompt_tokens"],
                "completion_tokens": feedback_usage["completion_tokens"],
                "total_tokens": feedback_usage["total_tokens"],
                "total_cost": feedback_usage["total_cost"],
                "response_time_seconds": feedback_time,
            }

            total_tokens += feedback_usage["total_tokens"]
            total_cost += feedback_usage["total_cost"]
            total_time += feedback_time

    except Exception as e:
        result["error"] = str(e)

    # Update totals
    result["metadata"]["total_tokens"] = total_tokens
    result["metadata"]["total_cost_usd"] = total_cost
    result["metadata"]["total_time_seconds"] = total_time

    return result
