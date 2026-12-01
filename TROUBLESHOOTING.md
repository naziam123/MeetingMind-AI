# Troubleshooting Guide

## 1. App Runs in "Offline / Demo Mode" Instead of Using Live AI

**Cause:** No valid API key is set in `.env`, or the selected provider key is missing/rate-limited.

**Solution:**
1. Copy `.env.example` to `.env`:
   ```bash
   copy .env.example .env
   ```
2. Set `AI_PROVIDER` (`gemini`, `groq`, or `openai`) and paste your key into `.env` (never commit `.env` to Git).
3. Restart `python app.py`.

---

## 2. Audio Upload Fails or Returns `400 Unsupported audio format`

**Cause:** File extension is not supported or exceeds the `50 MB` Flask `MAX_CONTENT_LENGTH` limit.

**Solution:**
- Supported extensions: `wav`, `mp3`, `m4a`, `webm`, `ogg`, `flac`.
- Ensure the audio file is under `50 MB`.
- For live Whisper transcription of uploaded audio, configure `GROQ_API_KEY` or `OPENAI_API_KEY` in `.env` (or pass the key in the UI settings). Without a transcription key, the system uses simulated STT output for offline demonstration.

---

## 3. Port `5000` Is Already in Use

**Cause:** Another local service (or previous Flask process) is using port `5000`.

**Solution:**
Set a custom port in `.env`:
```env
PORT=5050
```
Then access the dashboard at `http://localhost:5050`.

---

## 4. `ModuleNotFoundError: No module named 'flask'`

**Cause:** Dependencies are not installed in the active Python environment.

**Solution:**
```bash
pip install -r requirements.txt
```
If using a virtual environment, activate it before running `python app.py` or `python test_app.py`.

---

## 5. SQLite Database Issues or Resetting Local Data

**Cause:** Corrupted or stale local test entries in `data/meetings.db`.

**Solution:**
1. Stop the Flask server (`Ctrl + C`).
2. Delete `data/meetings.db`.
3. Restart `python app.py` — `database.init_db()` recreates clean `meetings` and `action_items` tables automatically.

---

## 6. Docker Volume Persistence

When running with `docker compose up --build`, make sure `./data` and `./uploads` exist and are writable so SQLite records persist across container restarts.
