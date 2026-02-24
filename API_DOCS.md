# SIM-AI Evaluation API

## Base URL

```
http://43.205.229.20
```

## Endpoints

### Health Check

```
GET /health/
```

**Response (200 OK):**
```json
{ "status": "ok" }
```

---

### Evaluate Student Idea

Runs **all 3 AI models** (Gemini 2.5 Flash, GPT-4o-mini, GPT-5) in parallel and returns scores + feedback from each.

```
POST /api/evaluate_students_ideas/
Content-Type: application/json
```

**Request Body:**

| Field | Type | Required | Default | Description |
|-------|------|----------|---------|-------------|
| `id` | string | Yes | — | Unique student/idea identifier (e.g. `SIM-2025-1234`) |
| `problem` | string | Yes | — | Problem statement the student is addressing |
| `solution` | string | Yes | — | Student's proposed solution |
| `is_feedback` | boolean | No | `true` | `true` for scores + feedback, `false` for scores only |

**Models Used (all run automatically):**

| Model | Provider |
|-------|----------|
| `gemini-2.5-flash` | Google |
| `gpt-4o-mini` | OpenAI |
| `gpt-5` | OpenAI |

---

## Examples

### Scores + Feedback (default)

```bash
curl -X POST http://43.205.229.20/api/evaluate_students_ideas/ \
  -H "Content-Type: application/json" \
  -d '{
    "id": "SIM-2025-1234",
    "problem": "Students in rural areas lack access to quality science labs, limiting their ability to perform experiments required by their curriculum.",
    "solution": "A mobile app that uses AR to simulate science experiments. Students point their phone camera at printed worksheets to see 3D chemical reactions, physics simulations, and biology dissections overlaid in augmented reality."
  }'
```

### Scores Only (no feedback)

```bash
curl -X POST http://43.205.229.20/api/evaluate_students_ideas/ \
  -H "Content-Type: application/json" \
  -d '{
    "id": "SIM-2025-5678",
    "problem": "Food waste in school cafeterias.",
    "solution": "A smart tray that weighs leftover food and displays waste stats on a dashboard.",
    "is_feedback": false
  }'
```

---

## Response Format

### Success (200 OK)

The response contains results from all 3 models under the `results` key:

```json
{
  "success": true,
  "input": {
    "problem": "Students in rural areas lack access to quality science labs...",
    "solution": "A mobile app that uses AR to simulate science experiments..."
  },
  "results": {
    "gemini-2.5-flash": {
      "metadata": {
        "cid": "SIM-2025-1234",
        "model": "gemini-2.5-flash",
        "mode": "score_and_feedback",
        "timestamp": "2026-02-24T14:00:00.000000",
        "total_tokens": 10410,
        "total_cost_usd": 0.0,
        "total_time_seconds": 22.5
      },
      "scores": {
        "novelty": { "score": 7.0, "reason": "..." },
        "usefulness": { "score": 8.0, "reason": "..." },
        "feasibility": { "score": 7.0, "reason": "..." },
        "scalability": { "score": 8.0, "reason": "..." },
        "sustainability": { "score": 8.0, "reason": "..." }
      },
      "feedback": "ACKNOWLEDGEMENT:\n..."
    },
    "gpt-4o-mini": {
      "metadata": { "..." },
      "scores": { "..." },
      "feedback": "ACKNOWLEDGEMENT:\n..."
    },
    "gpt-5": {
      "metadata": { "..." },
      "scores": { "..." },
      "feedback": "ACKNOWLEDGEMENT:\n..."
    }
  }
}
```

If a model fails, its entry will contain an `error` key instead:

```json
"gpt-5": {
  "error": "OpenAI API error: ..."
}
```

### Validation Error (400)

```json
{
  "success": false,
  "errors": {
    "problem": ["This field is required."],
    "solution": ["This field is required."]
  }
}
```

### All Models Failed (502)

```json
{
  "success": false,
  "error": "All upstream LLM services failed"
}
```

---

## Scoring Dimensions

Each dimension is scored **1-10** by every model:

| Dimension | What It Measures |
|-----------|-----------------|
| **Novelty** | Originality of the idea relative to existing solutions |
| **Usefulness** | Practical value and impact on the target problem |
| **Feasibility** | Technical and practical viability for student implementation |
| **Scalability** | Potential to expand reach across regions/demographics |
| **Sustainability** | Long-term viability without continuous external support |

---

## Notes

- All 3 models run **in parallel** — response time is ~20-60 seconds (not 3x slower)
- If one model fails, the other two results are still returned
- API keys are managed server-side; clients do not need to provide LLM credentials
- All requests are stateless; no data is persisted between calls
