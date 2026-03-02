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

Scores a student idea using **Gemini 2.5 Flash** and returns numeric scores across 5 dimensions plus a weighted total out of 100. No feedback, no reason text.

```
POST /api/evaluate_students_ideas/
Content-Type: application/json
```

**Request Body:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | string | Yes | Unique student/idea identifier (e.g. `SIM-2025-1234`) |
| `problem` | string | Yes | Problem statement the student is addressing |
| `solution` | string | Yes | Student's proposed solution |

---

## Examples

```bash
curl -X POST http://43.205.229.20/api/evaluate_students_ideas/ \
  -H "Content-Type: application/json" \
  -d '{
    "id": "SIM-2025-1234",
    "problem": "Students in rural areas lack access to quality science labs, limiting their ability to perform experiments required by their curriculum.",
    "solution": "A mobile app that uses AR to simulate science experiments. Students point their phone camera at printed worksheets to see 3D chemical reactions, physics simulations, and biology dissections overlaid in augmented reality."
  }'
```

---

## Response Format

### Success (200 OK)

```json
{
  "success": true,
  "input": {
    "problem": "Students in rural areas lack access to quality science labs...",
    "solution": "A mobile app that uses AR to simulate science experiments..."
  },
  "scores": {
    "novelty":        { "score": 7.0 },
    "usefulness":     { "score": 8.0 },
    "feasibility":    { "score": 7.0 },
    "scalability":    { "score": 9.0 },
    "sustainability": { "score": 9.0 }
  },
  "total_score": 78.3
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

### Evaluation Failed (502)

```json
{
  "success": false,
  "error": "..."
}
```

---

## Scoring Dimensions

Each dimension is scored **1–10** by Gemini 2.5 Flash:

| Dimension | Weight | What It Measures |
|-----------|--------|-----------------|
| **Novelty** | 25% | Originality of the idea relative to existing solutions |
| **Feasibility** | 25% | Technical and practical viability for student implementation |
| **Usefulness** | 16.7% | Practical value and impact on the target problem |
| **Scalability** | 16.7% | Potential to expand reach across regions/demographics |
| **Sustainability** | 16.7% | Long-term viability without continuous external support |

## total_score Formula

```
total_score = round(
    novelty/10 * 25 +
    feasibility/10 * 25 +
    usefulness/10 * (50/3) +
    scalability/10 * (50/3) +
    sustainability/10 * (50/3),
    1
)
```

Range: **10.0** (all dimensions score 1) → **100.0** (all dimensions score 10)

---

## Notes

- Single model (Gemini 2.5 Flash) — response time is ~10–30 seconds
- API keys are managed server-side; clients do not need to provide LLM credentials
- All requests are stateless; no data is persisted between calls
