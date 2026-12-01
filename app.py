"""
app.py - Flask Web Application & REST API Server
Main entry point for AI Meeting Summary & Action Tracker (B06 - FAIR-AI-06)
"""

import os
import json
import csv
import io
from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables from .env if present
load_dotenv()

import database
from services.transcription import transcribe_audio, allowed_file
from services.llm_extractor import extract_meeting_intelligence

app = Flask(__name__)
CORS(app)

# Uploads directory
UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB max audio upload


@app.route("/")
def index():
    """Renders the main dashboard interface."""
    return render_template("index.html")


@app.route("/api/samples", methods=["GET"])
def get_sample_meetings():
    """Returns sample meeting datasets including AMI Corpus and MeetingBank."""
    from services.dataset_evaluator import load_all_benchmark_datasets
    samples = []
    
    # 1. Load from sample_data/samples.json
    sample_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sample_data", "samples.json")
    if os.path.exists(sample_file):
        with open(sample_file, "r", encoding="utf-8") as f:
            samples.extend(json.load(f))

    # 2. Add benchmark datasets if not already included
    existing_titles = {s.get("title") for s in samples}
    for b in load_all_benchmark_datasets():
        if b.get("meeting_title") not in existing_titles:
            samples.append({
                "id": b.get("dataset_id"),
                "title": f"[{b.get('corpus')}] {b.get('meeting_title')}",
                "source": b.get("corpus"),
                "duration": b.get("duration", "N/A"),
                "transcript": b.get("transcript")
            })

    return jsonify(samples)


@app.route("/api/stats", methods=["GET"])
def get_stats():
    """Returns dashboard summary statistics."""
    stats = database.get_dashboard_stats()
    return jsonify(stats)


@app.route("/api/analyze", methods=["POST"])
def analyze_meeting():
    """
    Ingests audio recording/file or text transcript, performs AI extraction,
    stores result in SQLite database, and returns structured meeting data.
    """
    title = request.form.get("title", "").strip() or "Untitled Meeting"
    summary_type = request.form.get("summary_style", "concise")
    provider = request.form.get("provider", "").strip() or None
    api_key = request.form.get("api_key", "").strip() or None
    duration = request.form.get("duration", "N/A")
    raw_transcript = request.form.get("transcript", "").strip()

    stt_info = None

    # Handle Audio File Upload if provided
    if "audio" in request.files:
        audio_file = request.files["audio"]
        if audio_file and audio_file.filename != "":
            if not allowed_file(audio_file.filename):
                return jsonify({"error": "Unsupported audio format. Supported: wav, mp3, m4a, webm, ogg."}), 400

            save_path = os.path.join(app.config["UPLOAD_FOLDER"], audio_file.filename)
            audio_file.save(save_path)

            # Transcribe audio using Whisper service
            stt_result = transcribe_audio(save_path, api_key=api_key, provider=provider)
            stt_info = stt_result.get("engine")
            raw_transcript = stt_result.get("transcript", "")

    if not raw_transcript:
        return jsonify({"error": "Please provide meeting audio or a transcript to analyze."}), 400

    # Extract Structured Intelligence via LLM
    intelligence = extract_meeting_intelligence(
        transcript=raw_transcript,
        provider=provider,
        api_key=api_key,
        summary_type=summary_type
    )

    if not intelligence:
        return jsonify({"error": "Failed to analyze transcript. Please verify your settings or input."}), 500

    # Persist meeting and actions to SQLite database
    meeting_id = database.create_meeting(
        title=title,
        raw_transcript=raw_transcript,
        summary=intelligence.get("summary", ""),
        key_topics=intelligence.get("key_topics", []),
        decisions=intelligence.get("decisions", []),
        participants=intelligence.get("participants", []),
        action_items=intelligence.get("action_items", []),
        duration=duration
    )

    saved_meeting = database.get_meeting_by_id(meeting_id)
    saved_meeting["stt_engine"] = stt_info
    saved_meeting["ai_model"] = intelligence.get("ai_model")

    return jsonify({"success": True, "meeting": saved_meeting}), 201


@app.route("/api/meetings", methods=["GET"])
def list_meetings():
    """Lists all stored meetings."""
    meetings = database.get_all_meetings()
    return jsonify(meetings)


@app.route("/api/meetings/<int:meeting_id>", methods=["GET"])
def get_meeting(meeting_id):
    """Retrieves single meeting and all its action items."""
    meeting = database.get_meeting_by_id(meeting_id)
    if not meeting:
        return jsonify({"error": "Meeting not found"}), 404
    return jsonify(meeting)


@app.route("/api/meetings/<int:meeting_id>", methods=["DELETE"])
def delete_meeting(meeting_id):
    """Deletes a meeting and cascades delete to all associated actions."""
    success = database.delete_meeting(meeting_id)
    if not success:
        return jsonify({"error": "Meeting not found"}), 404
    return jsonify({"success": True})


@app.route("/api/actions", methods=["GET"])
def list_actions():
    """Returns all action items with optional filtering by status or priority."""
    status = request.args.get("status")
    priority = request.args.get("priority")
    actions = database.get_all_action_items(status=status, priority=priority)
    return jsonify(actions)


@app.route("/api/actions", methods=["POST"])
def add_action():
    """Manually adds a new action item to a meeting."""
    data = request.json or {}
    meeting_id = data.get("meeting_id")
    task = data.get("task", "").strip()
    assignee = data.get("assignee", "").strip() or "Unassigned"
    due_date = data.get("due_date", "TBD")
    priority = data.get("priority", "Medium")
    status = data.get("status", "Pending")

    if not meeting_id or not task:
        return jsonify({"error": "meeting_id and task are required"}), 400

    new_id = database.add_action_item(
        meeting_id=meeting_id,
        task=task,
        assignee=assignee,
        due_date=due_date,
        priority=priority,
        status=status
    )
    return jsonify({"success": True, "action_id": new_id}), 201


@app.route("/api/actions/<int:action_id>", methods=["PUT"])
def update_action(action_id):
    """Updates action item fields (task, assignee, due_date, priority, status)."""
    data = request.json or {}
    success = database.update_action_item(
        action_id=action_id,
        task=data.get("task", "Untitled Task"),
        assignee=data.get("assignee", "Unassigned"),
        due_date=data.get("due_date", "TBD"),
        priority=data.get("priority", "Medium"),
        status=data.get("status", "Pending")
    )
    if not success:
        return jsonify({"error": "Action item not found"}), 404
    return jsonify({"success": True})


@app.route("/api/actions/<int:action_id>/status", methods=["PATCH"])
def toggle_action_status(action_id):
    """Updates only the status of an action item."""
    data = request.json or {}
    new_status = data.get("status", "Pending")
    success = database.toggle_action_status(action_id, new_status)
    if not success:
        return jsonify({"error": "Action item not found"}), 404
    return jsonify({"success": True, "status": new_status})


@app.route("/api/actions/<int:action_id>", methods=["DELETE"])
def delete_action(action_id):
    """Deletes an action item."""
    success = database.delete_action_item(action_id)
    if not success:
        return jsonify({"error": "Action item not found"}), 404
    return jsonify({"success": True})


@app.route("/api/export/<int:meeting_id>/<string:export_format>", methods=["GET"])
def export_meeting(meeting_id, export_format):
    """Exports meeting report and actions as Markdown, JSON, or CSV."""
    meeting = database.get_meeting_by_id(meeting_id)
    if not meeting:
        return jsonify({"error": "Meeting not found"}), 404

    filename_safe = "".join(c if c.isalnum() else "_" for c in meeting["title"]).strip("_")

    # Format 1: Markdown (.md)
    if export_format == "md":
        md_content = f"""# {meeting['title']}
**Date:** {meeting['meeting_date']} | **Duration:** {meeting['duration']}

---

## 📌 Executive Summary
{meeting['summary']}

---

## 🎯 Key Topics Discussed
{chr(10).join(f"- {topic}" for topic in meeting['key_topics'])}

---

## ⚖️ Key Decisions
{chr(10).join(f"- {decision}" for decision in meeting['decisions'])}

---

## ✅ Action Items & Owners
| Task | Assignee | Due Date | Priority | Status |
| :--- | :--- | :--- | :--- | :--- |
"""
        for a in meeting["action_items"]:
            md_content += f"| {a['task']} | {a['assignee']} | {a['due_date']} | {a['priority']} | {a['status']} |\n"

        return Response(
            md_content,
            mimetype="text/markdown",
            headers={"Content-Disposition": f"attachment;filename={filename_safe}_report.md"}
        )

    # Format 2: JSON (.json)
    elif export_format == "json":
        return Response(
            json.dumps(meeting, indent=2),
            mimetype="application/json",
            headers={"Content-Disposition": f"attachment;filename={filename_safe}_data.json"}
        )

    # Format 3: CSV of Action Items (.csv)
    elif export_format == "csv":
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Meeting Title", "Task", "Assignee", "Due Date", "Priority", "Status"])
        for a in meeting["action_items"]:
            writer.writerow([meeting["title"], a["task"], a["assignee"], a["due_date"], a["priority"], a["status"]])
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-Disposition": f"attachment;filename={filename_safe}_actions.csv"}
        )

    return jsonify({"error": "Unsupported export format. Use 'md', 'json', or 'csv'."}), 400


@app.route("/api/datasets", methods=["GET"])
def get_datasets():
    """Returns all benchmark datasets (AMI Corpus & MeetingBank) with ground-truth annotations."""
    from services.dataset_evaluator import load_all_benchmark_datasets
    datasets = load_all_benchmark_datasets()
    return jsonify(datasets)


@app.route("/api/datasets/whisper-info", methods=["GET"])
def get_whisper_dataset_info():
    """Returns specifications of Whisper's 680,000-hour training dataset."""
    info_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets", "whisper_dataset_info.json")
    if os.path.exists(info_path):
        with open(info_path, "r", encoding="utf-8") as f:
            return jsonify(json.load(f))
    return jsonify({"error": "Whisper specs not found"}), 404


@app.route("/api/datasets/evaluate", methods=["POST"])
def evaluate_dataset():
    """
    Runs model inference on benchmark dataset and evaluates against ground truth
    using ROUGE-1, ROUGE-2, ROUGE-L, and Action Item Extraction F1 metrics.
    """
    from services.dataset_evaluator import run_benchmark_evaluation
    data = request.json or {}
    dataset_id = data.get("dataset_id")
    provider = data.get("provider")
    api_key = data.get("api_key")

    try:
        results = run_benchmark_evaluation(dataset_id=dataset_id, provider=provider, api_key=api_key)
        return jsonify({"success": True, "results": results})
    except Exception as e:
        return jsonify({"error": f"Evaluation error: {str(e)}"}), 500


@app.route("/api/datasets/download/finetune", methods=["GET"])
def download_finetune_dataset():
    """Downloads the standard JSONL LLM instruction-tuning dataset."""
    filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datasets", "training_finetune_dataset.jsonl")
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
        return Response(
            content,
            mimetype="application/jsonlines",
            headers={"Content-Disposition": "attachment;filename=meeting_llm_finetuning_dataset.jsonl"}
        )
    return jsonify({"error": "Dataset file not found"}), 404


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print("=" * 65)
    print(" AI Meeting Summary & Action Tracker (B06 - FAIR-AI-06)")
    print(f" Web Interface running at: http://localhost:{port}")
    print("=" * 65)
    app.run(host="0.0.0.0", port=port, debug=True)
