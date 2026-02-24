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
| `model` | string | No | `gemini-2.5-flash` | LLM model to use (see supported models below) |
| `is_feedback` | boolean | No | `true` | `true` for scores + feedback, `false` for scores only |

**Supported Models:**

| Model | Provider | Notes |
|-------|----------|-------|
| `gemini-2.5-flash` | Google | Default. Fast, cost-effective |
| `gpt-4o-mini` | OpenAI | Compact GPT model |
| `gpt-5` | OpenAI | Most capable |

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
    "model": "gpt-4o-mini",
    "is_feedback": false
  }'
```

---

## Response Format

### Success (200 OK)

```json
{
  "success": true,
  "metadata": {
    "cid": "SIM-2025-1234",
    "model": "gemini-2.5-flash",
    "mode": "score_and_feedback",
    "timestamp": "2025-06-15T10:30:00.123456",
    "total_tokens": 4521,
    "total_cost_usd": 0.002,
    "total_time_seconds": 12.5
  },
  "input": {
    "problem": "Students in rural areas lack access to quality science labs...",
    "solution": "A mobile app that uses AR to simulate science experiments..."
  },
  "scores": {
    "novelty": { "score": 6.0, "reason": "AR for education exists but applying it specifically to printed worksheets for rural students adds a contextual twist." },
    "usefulness": { "score": 8.0, "reason": "Directly addresses curriculum requirements for students who cannot access physical labs." },
    "feasibility": { "score": 7.0, "reason": "AR technology is mature; main challenge is content creation for each experiment." },
    "scalability": { "score": 8.0, "reason": "Digital distribution via app stores makes scaling straightforward across regions." },
    "sustainability": { "score": 7.0, "reason": "Ongoing content updates needed but no physical infrastructure required." }
  },
  "feedback": "ACKNOWLEDGEMENT:\nYou've identified a real gap in rural science education...\n\nWHAT YOU DID WELL:\n..."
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

### LLM Service Error (502)

```json
{
  "success": false,
  "error": "Upstream LLM service error"
}
```

---

## Scoring Dimensions

Each dimension is scored **1-10**:

| Dimension | What It Measures |
|-----------|-----------------|
| **Novelty** | Originality of the idea relative to existing solutions |
| **Usefulness** | Practical value and impact on the target problem |
| **Feasibility** | Technical and practical viability for student implementation |
| **Scalability** | Potential to expand reach across regions/demographics |
| **Sustainability** | Long-term viability without continuous external support |

---

## Notes

- Response times vary from 5-60 seconds depending on model and whether feedback is requested
- API keys are managed server-side; clients do not need to provide LLM credentials
- All requests are stateless; no data is persisted between calls
