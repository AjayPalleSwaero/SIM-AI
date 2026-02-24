import logging

from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from src.evaluator import evaluate_idea

from .serializers import EvaluateIdeaSerializer

logger = logging.getLogger(__name__)


@api_view(["POST"])
def evaluate_students_ideas(request):
    """Evaluate a student innovation idea and return scores (+ optional feedback)."""
    serializer = EvaluateIdeaSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(
            {"success": False, "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )

    data = serializer.validated_data
    model = data.get("model", "gemini-2.5-flash")
    mode = "score_and_feedback" if data.get("is_feedback", True) else "score"

    idea = {
        "cid": data["id"],
        "problem": data["problem"],
        "solution": data["solution"],
    }

    try:
        result = evaluate_idea(idea=idea, model=model, mode=mode)
    except Exception:
        logger.exception("LLM evaluation failed")
        return Response(
            {"success": False, "error": "Upstream LLM service error"},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    # If evaluate_idea returned an error in its result dict
    if result.get("error"):
        logger.error("evaluate_idea error: %s", result["error"])
        return Response(
            {"success": False, "error": "Upstream LLM service error"},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response({
        "success": True,
        "metadata": result["metadata"],
        "input": result["input"],
        "scores": result["scores"],
        "feedback": result.get("feedback"),
    })
