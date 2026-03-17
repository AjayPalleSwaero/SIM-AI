# SIM-AI — Student Innovation Scoring API

A Django REST API that scores student innovation ideas across five dimensions using Google Gemini 2.5 Flash. Returns a weighted 0–100 total score suitable for ranking and filtering submissions.

---

## Scoring Dimensions

| Dimension | Weight |
|---|---|
| Novelty | 25% |
| Feasibility | 25% |
| Usefulness | 16.7% |
| Scalability | 16.7% |
| Sustainability | 16.7% |

Each dimension is scored 0–10 by the LLM. The weighted total is rounded to one decimal place.

---

## API Keys

| Key | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | **Required** | Gemini 2.5 Flash scoring |
| `OPENAI_API_KEY` | Optional | Batch runner only |
| `DJANGO_SECRET_KEY` | Recommended | Set a real key in production |

---

## Prerequisites

- Python 3.10+
- A Google Gemini API key ([get one here](https://aistudio.google.com/app/apikey))

---

## Setup

```bash
# 1. Clone and enter the repo
git clone https://github.com/<your-username>/SIM-AI.git
cd SIM-AI

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment variables
cp .env.example .env
# Edit .env and fill in your GEMINI_API_KEY (and optionally DJANGO_SECRET_KEY)

# 5. Start the development server
cd api
python manage.py runserver
```

---

## Environment Variables (`.env`)

```dotenv
GEMINI_API_KEY=your-gemini-api-key-here
OPENAI_API_KEY=your-openai-api-key-here   # optional
DJANGO_SECRET_KEY=your-django-secret-key  # optional in dev
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
```

---

## API Reference

### Health check

```bash
curl http://localhost:8000/health/
```

```json
{"status": "ok"}
```

### Evaluate a student idea

```bash
curl -X POST http://localhost:8000/api/evaluate_students_ideas/ \
  -H "Content-Type: application/json" \
  -d '{
    "id": "SIM-2025-001",
    "problem": "Urban food waste reaches 30% before produce reaches consumers.",
    "solution": "A mobile app connecting surplus produce from restaurants to food banks in real time."
  }'
```

```json
{
  "success": true,
  "input": {
    "problem": "Urban food waste reaches 30% before produce reaches consumers.",
    "solution": "A mobile app connecting surplus produce from restaurants to food banks in real time."
  },
  "scores": {
    "novelty":         {"score": 7.0},
    "feasibility":     {"score": 8.0},
    "usefulness":      {"score": 9.0},
    "scalability":     {"score": 8.0},
    "sustainability":  {"score": 8.0}
  },
  "total_score": 80.8
}
```

**Request fields**

| Field | Type | Required | Description |
|---|---|---|---|
| `id` | string | Yes | Unique idea/student identifier |
| `problem` | string | Yes | Problem statement |
| `solution` | string | Yes | Proposed solution |

**Error responses**

| Status | Meaning |
|---|---|
| 400 | Missing or invalid request fields |
| 502 | LLM call failed (check `GEMINI_API_KEY`) |

---

## Run Tests

Tests are fully mocked — no API keys needed.

```bash
# From repo root (with .venv activated)
pytest tests/ -v
```

---

## Batch Runner

Score a CSV of ideas in bulk:

```bash
# From repo root
python batch_runner.py --input data/ideas.csv --output results/
```

The CSV must have columns: `cid`, `problem`, `solution`.

---

## Project Structure

```
SIM-AI/
├── api/                        # Django project
│   ├── config/                 # Settings, URLs, WSGI
│   ├── evaluate/               # Scoring endpoint (views, serializers)
│   └── manage.py
├── src/                        # Core logic (LLM client, prompts, evaluator)
│   ├── evaluator.py
│   ├── llm_client.py
│   ├── score_prompts.py
│   └── utils.py
├── data/                       # Sample input data
├── tests/                      # Pytest test suite (all mocked)
├── batch_runner.py             # CLI batch scorer
├── .env.example                # Environment variable template
├── pytest.ini                  # Pytest configuration
└── requirements.txt
```

---

## Deployment

See `api/deploy/` for systemd service and nginx configuration files for EC2 deployment.
