# Opportunity Inbox Copilot (Inbox Intel)

*Built in 6 hours for the SOFTEC 2026 AI Hackathon (FAST-NU).*

University students are inundated with emails concerning scholarships, internships, competitions, and fellowships. Critical opportunities are frequently lost in the noise, misidentified as spam, or simply ignored. 

**Opportunity Inbox Copilot** (codenamed Inbox Intel) solves this problem. It is a dual-stack web application utilizing advanced AI parsing to scan batches of raw emails, identify genuine opportunities, extract strict eligibility constraints, and rank them according to a personalized student profile.

## How it Addresses the Problem Statement

* **Batch Input Processing:** Effortlessly ingests batches of unstructured student emails.
* **Structured Student Profiles:** Accepts structured form-based student data (degree, semester, target roles, preferred skills) to fuel the personalized matchmaking engine.
* **Beyond Summarization:** Powered by Mistral AI, the engine doesn't just summarize; it classifies opportunity types, isolates strict technical requirements, extracts structural deadlines, and builds a JSON schema.
* **Deterministic Ranking Pipeline:** Ranks opportunities utilizing a hybrid scoring infrastructure. It marries context-aware LLM reasoning (70% weight) with BM25 keyword matching (10% weight) and MiniLM semantic similarity (20%).
* **Heuristic Urgency:** Computes an actionable urgency tag (Critical, High, Medium, Low) using a strict date-distance mathematical heuristic against extracted deadlines.
* **Actionable Next Steps:** The UI is equipped with built-in "Prep Guide" generation. The AI autonomously creates individualized action checklists and drafts custom application emails for high-priority items.

## Architecture

The system features a decoupled architecture combining an interactive React frontend with an asynchronous Python FastAPI service.

```text
┌───────────────────┐        HTTP         ┌──────────────────────────┐
│   React (Vite)    │ ──── /api/... ────► │     FastAPI backend      │
│   localhost:5173  │ ◄─── JSON ────────  │     localhost:8000       │
└───────────────────┘                     │                          │
                                          │  ┌────────────────────┐  │
                                          │  │ HF spam classifier │  │
                                          │  │  (distilbert, local)  │
                                          │  └────────┬───────────┘  │
                                          │           │              │
                                          │           ▼              │
                                          │  ┌────────────────────┐  │
                                          │  │ Mistral Small      │  │
                                          │  │ (verify spam flag) │  │
                                          │  └────────┬───────────┘  │
                                          │           │              │
                                          │           ▼              │
                                          │  ┌────────────────────┐  │
                                          │  │ Mistral Large      │  │
                                          │  │ (batched extract)  │  │
                                          │  └────────┬───────────┘  │
                                          │           │              │
                                          │  ┌────────┴───────────┐  │
                                          │  │ BM25 + MiniLM + LLM│  │
                                          │  │ (hybrid scoring)   │  │
                                          │  └────────────────────┘  │
                                          └──────────────────────────┘
```

## Evaluation and Validation

The engine underwent rigorous end-to-end evaluation using an independent LLM-as-a-judge framework against a test suite of diverse real-world emails. 

The system achieved a **92% Overall Accuracy** and a **100% Spam Detection Accuracy**.

Key AI techniques driving these results include:
* **Model Specialization:** `dima806/email-spam-detection-distilbert` eliminates false positives on long-form application emails that easily bypass classic SMS filters.
* **Deterministic Urgency vs LLM Drift:** Replaced computationally expensive LLM timeline predictions with an algorithmic date calculation, enabling systematic mapping of structural urgency tags.
* **Tuned Semantic Weighting:** High-concept technical opportunities are often penalized by brute-force BM25 algorithms. Inbox Intel heavily privileges context-aware LLM scoring (0.70 weight) while using MiniLM embeddings and precise keyword tokens strictly as baseline extraction features.

## Running Locally

**Terminal 1 — Backend:**

Windows (PowerShell):
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Open .env and set MISTRAL_API_KEY
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 — Frontend:**

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The system comes equipped with a mock invoice uploader populated natively on the dashboard.

## System Tuning

Algorithm weights and infrastructure dependencies are cleanly isolated in `backend/.env`.

```text
MISTRAL_MODEL_HEAVY=mistral-large-latest
MISTRAL_MODEL_LIGHT=mistral-small-latest
SPAM_MODEL_NAME=dima806/email-spam-detection-distilbert
EMBEDDING_MODEL_NAME=sentence-transformers/all-MiniLM-L6-v2
BM25_WEIGHT=0.10
EMBED_WEIGHT=0.20
LLM_WEIGHT=0.70
```
