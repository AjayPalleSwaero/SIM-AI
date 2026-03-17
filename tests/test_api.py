"""
API test suite — all tests are fully mocked; no API keys required.

Mock target: api.evaluate.views.evaluate_idea
  (the name is already bound in views via `from src.evaluator import evaluate_idea`,
   so patching the views module's reference is what takes effect at call time)
"""

from unittest.mock import patch

import django
import pytest
from django.test import Client

# ---------------------------------------------------------------------------
# Mock data
# ---------------------------------------------------------------------------

MOCK_SCORES = {
    "novelty":        {"score": 7.0},
    "feasibility":    {"score": 7.0},
    "usefulness":     {"score": 8.0},
    "scalability":    {"score": 9.0},
    "sustainability": {"score": 8.0},
}

MOCK_RESULT_OK = {
    "scores": MOCK_SCORES,
    "error": None,
}

# novelty 7/10×25 + feasibility 7/10×25 + usefulness 8/10×(50/3)
# + scalability 9/10×(50/3) + sustainability 8/10×(50/3) = 76.667 → 76.7
EXPECTED_TOTAL = 76.7

VALID_PAYLOAD = {
    "id": "TEST-001",
    "problem": "Farmers lose 30% of crops to pests.",
    "solution": "A mobile app using computer vision to detect pests early.",
}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def client():
    return Client()


# ---------------------------------------------------------------------------
# Group 1: Health endpoint
# ---------------------------------------------------------------------------

class TestHealthEndpoint:
    def test_get_returns_200_ok(self, client):
        response = client.get("/health/")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}

    def test_response_body_is_status_ok(self, client):
        # Health view is a plain Django function (no method restriction); verify body shape
        response = client.get("/health/")
        assert response.json() == {"status": "ok"}
        assert response["Content-Type"] == "application/json"


# ---------------------------------------------------------------------------
# Group 2: Valid input
# ---------------------------------------------------------------------------

PATCH_TARGET = "evaluate.views.evaluate_idea"


class TestEvaluateValidInput:
    def _post(self, client, payload=None):
        with patch(PATCH_TARGET, return_value=MOCK_RESULT_OK) as mock:
            resp = client.post(
                "/api/evaluate_students_ideas/",
                data=payload or VALID_PAYLOAD,
                content_type="application/json",
            )
            return resp, mock

    def test_scores_present_in_response(self, client):
        resp, _ = self._post(client)
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert "scores" in body

    def test_all_five_dimensions_returned(self, client):
        resp, _ = self._post(client)
        scores = resp.json()["scores"]
        for dim in ("novelty", "feasibility", "usefulness", "scalability", "sustainability"):
            assert dim in scores, f"Missing dimension: {dim}"
            assert scores[dim]["score"] is not None

    def test_total_score_in_valid_range(self, client):
        resp, _ = self._post(client)
        total = resp.json()["total_score"]
        assert 10 <= total <= 100

    def test_total_score_weighted_value(self, client):
        resp, _ = self._post(client)
        assert resp.json()["total_score"] == EXPECTED_TOTAL

    def test_input_echoed_in_response(self, client):
        resp, _ = self._post(client)
        inp = resp.json()["input"]
        assert inp["problem"] == VALID_PAYLOAD["problem"]
        assert inp["solution"] == VALID_PAYLOAD["solution"]

    def test_evaluate_idea_called_with_gemini_model(self, client):
        _, mock = self._post(client)
        assert mock.called
        _, call_kwargs = mock.call_args
        assert call_kwargs.get("model") == "gemini-2.5-flash"


# ---------------------------------------------------------------------------
# Group 3: Validation errors
# ---------------------------------------------------------------------------

class TestEvaluateValidationErrors:
    def _post_raw(self, client, payload):
        with patch(PATCH_TARGET, return_value=MOCK_RESULT_OK):
            return client.post(
                "/api/evaluate_students_ideas/",
                data=payload,
                content_type="application/json",
            )

    def test_missing_id_returns_400(self, client):
        resp = self._post_raw(client, {"problem": "p", "solution": "s"})
        assert resp.status_code == 400
        body = resp.json()
        assert body["success"] is False
        assert "id" in body["errors"]

    def test_missing_problem_returns_400(self, client):
        resp = self._post_raw(client, {"id": "T1", "solution": "s"})
        assert resp.status_code == 400
        body = resp.json()
        assert body["success"] is False
        assert "problem" in body["errors"]

    def test_missing_solution_returns_400(self, client):
        resp = self._post_raw(client, {"id": "T1", "problem": "p"})
        assert resp.status_code == 400
        body = resp.json()
        assert body["success"] is False
        assert "solution" in body["errors"]

    def test_empty_body_returns_400(self, client):
        resp = self._post_raw(client, {})
        assert resp.status_code == 400
        body = resp.json()
        assert body["success"] is False
        assert "errors" in body

    def test_get_method_not_allowed(self, client):
        resp = client.get("/api/evaluate_students_ideas/")
        assert resp.status_code == 405


# ---------------------------------------------------------------------------
# Group 4: LLM failure
# ---------------------------------------------------------------------------

class TestEvaluateLLMFailure:
    def test_evaluate_idea_returns_error_gives_502(self, client):
        error_result = {"scores": {}, "error": "API quota exceeded"}
        with patch(PATCH_TARGET, return_value=error_result):
            resp = client.post(
                "/api/evaluate_students_ideas/",
                data=VALID_PAYLOAD,
                content_type="application/json",
            )
        assert resp.status_code == 502
        body = resp.json()
        assert body["success"] is False

    def test_evaluate_idea_raises_exception_gives_502(self, client):
        with patch(PATCH_TARGET, side_effect=RuntimeError("network timeout")):
            resp = client.post(
                "/api/evaluate_students_ideas/",
                data=VALID_PAYLOAD,
                content_type="application/json",
            )
        assert resp.status_code == 502
        body = resp.json()
        assert body["success"] is False
