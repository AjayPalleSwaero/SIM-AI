import logging

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from src.evaluator import evaluate_idea

from .serializers import EvaluateIdeaSerializer

logger = logging.getLogger(__name__)

WEIGHTS = {
    "novelty":        25.0,
    "feasibility":    25.0,
    "usefulness":     50.0 / 3,
    "scalability":    50.0 / 3,
    "sustainability": 50.0 / 3,
}


def _run_model(idea, model, mode):
    """Run evaluate_idea for a single model. Returns (model_name, result_dict)."""
    try:
        result = evaluate_idea(idea=idea, model=model, mode=mode)
        if result.get("error"):
            logger.error("evaluate_idea error for %s: %s", model, result["error"])
            return model, {"error": result["error"]}
        return model, {"scores": result["scores"]}
    except Exception as e:
        logger.exception("LLM evaluation failed for %s", model)
        return model, {"error": str(e)}


@api_view(["POST"])
def evaluate_students_ideas(request):
    """Evaluate a student innovation idea with Gemini and return numeric scores."""
    serializer = EvaluateIdeaSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"success": False, "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    idea = {
        "cid": data["id"],
        "problem": data["problem"],
        "solution": data["solution"],
    }

    _, model_result = _run_model(idea, "gemini-2.5-flash", "score")

    if "error" in model_result:
        return Response(
            {"success": False, "error": model_result["error"]},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    scores = model_result["scores"]

    total_score = round(
        sum(scores[p]["score"] / 10 * w for p, w in WEIGHTS.items() if scores.get(p) and scores[p]["score"] is not None),
        1,
    )

    return Response({
        "success": True,
        "input": {"problem": data["problem"], "solution": data["solution"]},
        "scores": scores,
        "total_score": total_score,
    })
