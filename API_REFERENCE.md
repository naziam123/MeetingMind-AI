# MeetingMind AI — REST API Reference

## Base URL

```text
http://localhost:5000
```

All API endpoints return JSON unless otherwise noted (such as file downloads on `/api/export/...` and `/api/datasets/download/finetune`).

---

## Dashboard & Samples

### Render Dashboard UI
```http
GET /
```
Returns the single-page web interface (`templates/index.html`).

### Get Sample Meetings
```http
GET /api/samples
```
Returns pre-loaded sample meetings from `sample_data/samples.json` merged with AMI Corpus and MeetingBank benchmark entries.

### Get Dashboard Statistics
```http
GET /api/stats
```
Returns aggregate counts (`total_meetings`, `total_actions`, `completed_actions`, and status/priority breakdowns).

---

## Meeting Analysis & Management

### Analyze Audio or Transcript
```http
POST /api/analyze
Content-Type: multipart/form-data
```
**Form Fields:**
- `title` (optional): Meeting title (defaults to `"Untitled Meeting"`)
- `summary_style` (optional): `"concise"` (default), `"detailed"`, or `"bulleted"`
- `provider` (optional): `"gemini"`, `"groq"`, `"openai"`, or `"demo"`
- `api_key` (optional): Provider API key (overrides `.env` for the request)
- `duration` (optional): Meeting duration label (defaults to `"N/A"`)
- `transcript` (optional): Raw meeting transcript text
- `audio` (optional file): Audio file (`wav`, `mp3`, `m4a`, `webm`, `ogg`, `flac`, max `50 MB`)

*Either `audio` or `transcript` must be provided.*

**Response (`201 Created`):**
```json
{
  "success": true,
  "meeting": {
    "id": 1,
    "title": "Sprint Planning",
    "summary": "...",
    "key_topics": ["..."],
    "decisions": ["..."],
    "participants": ["..."],
    "action_items": [...],
    "stt_engine": "Groq Whisper (whisper-large-v3)",
    "ai_model": "Google Gemini (gemini-1.5-flash / 2.0-flash)"
  }
}
```

### List All Meetings
```http
GET /api/meetings
```

### Get Single Meeting
```http
GET /api/meetings/<meeting_id>
```

### Delete Meeting
```http
DELETE /api/meetings/<meeting_id>
```
Deletes the meeting and cascades deletion to all linked `action_items`.

---

## Action Items API

### List Action Items
```http
GET /api/actions?status=Pending&priority=High
```
**Query Parameters (optional):**
- `status`: `Pending`, `In Progress`, `Completed`
- `priority`: `High`, `Medium`, `Low`

### Add Action Item
```http
POST /api/actions
Content-Type: application/json
```
**Body:**
```json
{
  "meeting_id": 1,
  "task": "Finalize API documentation",
  "assignee": "Naziam",
  "due_date": "Friday",
  "priority": "High",
  "status": "Pending"
}
```

### Update Action Item
```http
PUT /api/actions/<action_id>
Content-Type: application/json
```
**Body:**
```json
{
  "task": "Updated task description",
  "assignee": "Shaurya",
  "due_date": "Next Monday",
  "priority": "Medium",
  "status": "In Progress"
}
```

### Toggle Action Item Status
```http
PATCH /api/actions/<action_id>/status
Content-Type: application/json
```
**Body:**
```json
{
  "status": "Completed"
}
```

### Delete Action Item
```http
DELETE /api/actions/<action_id>
```

---

## Export API

### Export Meeting Report
```http
GET /api/export/<meeting_id>/<export_format>
```
**Supported Formats (`export_format`):**
- `md` — Downloadable Markdown minutes (`text/markdown`)
- `json` — Downloadable JSON archive (`application/json`)
- `csv` — Downloadable CSV of action items (`text/csv`)

---

## Benchmark & Dataset API

### List Benchmark Datasets
```http
GET /api/datasets
```
Returns AMI Corpus and MeetingBank samples with ground-truth summaries and action items.

### Get Whisper Pre-Training Specs
```http
GET /api/datasets/whisper-info
```
Returns `datasets/whisper_dataset_info.json`.

### Run Benchmark Evaluation
```http
POST /api/datasets/evaluate
Content-Type: application/json
```
**Body:**
```json
{
  "dataset_id": "AMI-ES2002a",
  "provider": "gemini",
  "api_key": ""
}
```
Returns ROUGE-1, ROUGE-2, ROUGE-L, and Action Item Precision/Recall/F1 metrics.

### Download Fine-Tuning Dataset
```http
GET /api/datasets/download/finetune
```
Streams `datasets/training_finetune_dataset.jsonl`.
