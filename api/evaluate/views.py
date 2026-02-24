import logging
from concurrent.futures import ThreadPoolExecutor

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from src.evaluator import evaluate_idea

from .serializers import EvaluateIdeaSerializer

logger = logging.getLogger(__name__)

MODELS = ["gemini-2.5-flash", "gpt-4o-mini", "gpt-5"]


def _run_model(idea, model, mode):
    """Run evaluate_idea for a single model. Returns (model_name, result_dict)."""
    try:
        result = evaluate_idea(idea=idea, model=model, mode=mode)
        if result.get("error"):
            logger.error("evaluate_idea error for %s: %s", model, result["error"])
            return model, {"error": result["error"]}
        return model, {
            "metadata": result["metadata"],
            "scores": result["scores"],
            "feedback": result.get("feedback"),
        }
    except Exception as e:
        logger.exception("LLM evaluation failed for %s", model)
        return model, {"error": str(e)}


@api_view(["POST"])
def evaluate_students_ideas(request):
    """Evaluate a student innovation idea across all 3 models in parallel."""
    serializer = EvaluateIdeaSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"success": False, "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    mode = "score_and_feedback" if data.get("is_feedback", True) else "score"

    idea = {
        "cid": data["id"],
        "problem": data["problem"],
        "solution": data["solution"],
    }

    # Run all 3 models in parallel (I/O-bound LLM calls)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(_run_model, idea, model, mode) for model in MODELS]
        model_results = dict(f.result() for f in futures)

    # Check if ALL models failed
    all_failed = all("error" in v for v in model_results.values())
    if all_failed:
        return Response(
            {"success": False, "error": "All upstream LLM services failed"},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response({
        "success": True,
        "input": {"problem": data["problem"], "solution": data["solution"]},
        "results": model_results,
    })
