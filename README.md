# MeetingMind AI — AI Meeting Summary & Action Tracker

**Project Code:** `B06 — FAIR-AI-06`  
**Stack:** Python · Flask REST API · SQLite · Whisper STT · Gemini / Groq / OpenAI · Tailwind CSS · Docker

MeetingMind AI converts meeting audio recordings, live microphone streams, or raw transcripts into structured executive summaries, key topics, consensus decisions, and trackable action items with assignees, due dates, and priority levels.

---

## Quick Start Guide

### Option 1: Run Locally with Python

1. **Clone the repository:**
   ```bash
   git clone https://github.com/naziam123/MeetingMind-AI.git
   cd MeetingMind-AI
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables (optional):**
   ```bash
   copy .env.example .env
   ```
   Add one or more API keys in `.env`:
   - `GEMINI_API_KEY` — Google AI Studio (`gemini-2.0-flash` / `gemini-1.5-flash`)
   - `GROQ_API_KEY` — Groq Console (`whisper-large-v3` STT & `llama-3.3-70b-versatile`)
   - `OPENAI_API_KEY` — OpenAI (`whisper-1` & `gpt-4o-mini`)

   > If no API keys are provided, the app automatically runs in **Smart Offline NLP Fallback Mode** (rule-based parsing + simulated STT for audio uploads) so you can run and demo it without internet or API credits.

4. **Start the server:**
   ```bash
   python app.py
   ```
   *(On Windows, you can also double-click `run.bat`.)*

5. **Open in your browser:**
   ```text
   http://localhost:5000
   ```

### Option 2: Run with Docker

```bash
docker compose up --build
```
The dashboard will be available at `http://localhost:5000`, with SQLite data persisted in `./data` and audio uploads in `./uploads`.

---

## Features Overview

### Speech-to-Text & Multi-Modal Input
- Upload meeting audio (`wav`, `mp3`, `m4a`, `webm`, `ogg`, `flac`, max `50 MB`)
- Record live audio directly in the browser via HTML5 `MediaRecorder`
- Paste raw multi-speaker text transcripts
- Load pre-bundled samples (`sample_data/samples.json`, AMI Corpus, MeetingBank)

### Structured AI Intelligence Extraction
- Enforces strict JSON schema output across **Google Gemini**, **Groq Llama 3.3**, and **OpenAI GPT-4o-mini**
- Automatic fallback to the built-in **Smart Offline NLP Heuristic Engine** when offline or unauthenticated
- Extracts executive summary (`concise`, `detailed`, or `bulleted`), key topics, decisions, participants, and structured action items

### Interactive Action Tracker & Persistence
- Relational SQLite persistence (`data/meetings.db`) with `meetings` and `action_items` tables (`ON DELETE CASCADE`)
- Create, edit, delete, and toggle action item status (`Pending` -> `In Progress` -> `Completed`)
- Filter action items by status, priority, and search query

### Export & Quantitative Benchmarking
- Export meeting reports in **Markdown (`.md`)**, **JSON (`.json`)**, and **CSV (`.csv`)**
- Evaluate extraction quality against **AMI Meeting Corpus** and **MeetingBank** ground truth using **ROUGE-1**, **ROUGE-2**, **ROUGE-L**, and **Action Item Precision / Recall / F1**
- Download the included instruction-tuning dataset (`datasets/training_finetune_dataset.jsonl`)

---

## System Architecture

```text
+----------------------------------------------------------------------+
|                Web Dashboard (templates/index.html + app.js)         |
|  Audio Upload / Mic Recorder | Summary & Decisions | Action Tracker  |
+-----------------------------------+----------------------------------+
                                    | REST API (HTTP/JSON)
+-----------------------------------v----------------------------------+
|                   Flask Application Server (app.py)                  |
|            Route Controllers | Export Serializers | CORS             |
+----------------+----------------------------------+------------------+
                 |                                  |
     +-----------v------------+         +-----------v------------+
     | services/              |         | database.py            |
     | - transcription.py     |         | - SQLite (meetings.db) |
     | - llm_extractor.py     |         | - CRUD & Cascade       |
     | - dataset_evaluator.py |         |                        |
     +------------------------+         +------------------------+
```

---

## Project Structure

```text
MeetingMind-AI/
├── app.py                        # Flask REST API server and export endpoints
├── database.py                   # SQLite schema & CRUD operations
├── test_app.py                   # Unit & integration test suite
├── requirements.txt              # Python dependencies
├── run.bat                       # Windows quick-start launcher
├── Dockerfile                    # Container image definition
├── docker-compose.yml            # Container orchestration with persistent volumes
├── .env.example                  # Environment variable template (keys left blank)
├── API_REFERENCE.md              # REST API endpoint documentation
├── TROUBLESHOOTING.md            # Common setup & runtime fixes
├── DATASET.md                    # Benchmark & fine-tuning dataset specs
├── services/
│   ├── __init__.py
│   ├── transcription.py          # Whisper STT (Groq / OpenAI) + offline fallback
│   ├── llm_extractor.py          # Strict JSON LLM extraction + offline NLP parser
│   └── dataset_evaluator.py      # ROUGE-1/2/L and Action Item F1 evaluator
├── datasets/
│   ├── ami_corpus/               # AMI Meeting Corpus benchmark samples
│   ├── meetingbank/              # MeetingBank benchmark samples
│   ├── training_finetune_dataset.jsonl
│   └── whisper_dataset_info.json
├── sample_data/
│   └── samples.json              # Pre-loaded sample meetings
├── static/
│   ├── css/style.css
│   └── js/app.js
└── templates/
    └── index.html
```

---

## Running Tests

Run the automated test suite (`unittest`):

```bash
python test_app.py
```

Verifies SQLite initialization, sample loading, `/api/analyze`, meeting retrieval, action item CRUD (`POST`/`PATCH`/`PUT`/`DELETE`), multi-format exports (`md`/`json`/`csv`), and AMI/MeetingBank benchmark evaluation.

---

## Documentation

- **API Reference:** [`API_REFERENCE.md`](API_REFERENCE.md)
- **Troubleshooting Guide:** [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md)
- **Dataset Specifications:** [`DATASET.md`](DATASET.md)

---

## Next Steps

1. Run `python test_app.py` to verify your local environment.
2. Add a free Groq or Gemini key in `.env` for live Whisper transcription and LLM extraction.
3. Try analyzing one of the pre-loaded AMI or MeetingBank samples from the dashboard.
