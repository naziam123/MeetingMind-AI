"""
database.py - SQLite Database Management Layer for AI Meeting Tracker
Handles schema initialization and complete CRUD operations for meetings and action items.
"""

import sqlite3
import json
import os
from datetime import datetime

# Database file location (stored in data/ directory for Docker & local persistence)
DB_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "meetings.db")


def get_db_connection():
    """Returns a SQLite connection with dict-like row access and foreign key enforcement."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db():
    """Initializes the SQLite database tables if they do not already exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Table 1: Meetings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS meetings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            meeting_date TEXT NOT NULL,
            duration TEXT,
            raw_transcript TEXT NOT NULL,
            summary TEXT NOT NULL,
            key_topics TEXT,
            decisions TEXT,
            participants TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Table 2: Action Items (Relational with CASCADE delete)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS action_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            meeting_id INTEGER NOT NULL,
            task TEXT NOT NULL,
            assignee TEXT NOT NULL,
            due_date TEXT,
            priority TEXT DEFAULT 'Medium',
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (meeting_id) REFERENCES meetings(id) ON DELETE CASCADE
        );
    """)

    conn.commit()
    conn.close()


def create_meeting(title, raw_transcript, summary, key_topics, decisions, participants, action_items, duration=None, meeting_date=None):
    """
    Saves an analyzed meeting and its associated action items in a single atomic transaction.
    Returns the newly created meeting ID.
    """
    if not meeting_date:
        meeting_date = datetime.now().strftime("%Y-%m-%d %H:%M")
    if not duration:
        duration = "N/A"

    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO meetings (title, meeting_date, duration, raw_transcript, summary, key_topics, decisions, participants)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        title,
        meeting_date,
        duration,
        raw_transcript,
        summary,
        json.dumps(key_topics or []),
        json.dumps(decisions or []),
        json.dumps(participants or [])
    ))

    meeting_id = cursor.lastrowid

    # Insert structured action items
    for item in (action_items or []):
        cursor.execute("""
            INSERT INTO action_items (meeting_id, task, assignee, due_date, priority, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            meeting_id,
            item.get("task", "Untitled Task"),
            item.get("assignee", "Unassigned"),
            item.get("due_date", "TBD"),
            item.get("priority", "Medium"),
            item.get("status", "Pending")
        ))

    conn.commit()
    conn.close()
    return meeting_id


def get_all_meetings():
    """Retrieves all meetings with count of total and completed action items."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT 
            m.id, m.title, m.meeting_date, m.duration, m.summary, m.created_at,
            COUNT(a.id) AS total_actions,
            SUM(CASE WHEN a.status = 'Completed' THEN 1 ELSE 0 END) AS completed_actions
        FROM meetings m
        LEFT JOIN action_items a ON m.id = a.meeting_id
        GROUP BY m.id
        ORDER BY m.id DESC
    """)
    rows = cursor.fetchall()
    conn.close()

    meetings = []
    for row in rows:
        meetings.append({
            "id": row["id"],
            "title": row["title"],
            "meeting_date": row["meeting_date"],
            "duration": row["duration"],
            "summary": row["summary"],
            "created_at": row["created_at"],
            "total_actions": row["total_actions"],
            "completed_actions": row["completed_actions"] or 0
        })
    return meetings


def get_meeting_by_id(meeting_id):
    """Retrieves full details of a specific meeting including its parsed lists and action items."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM meetings WHERE id = ?", (meeting_id,))
    meeting_row = cursor.fetchone()

    if not meeting_row:
        conn.close()
        return None

    cursor.execute("SELECT * FROM action_items WHERE meeting_id = ? ORDER BY id ASC", (meeting_id,))
    action_rows = cursor.fetchall()
    conn.close()

    actions = [
        {
            "id": a["id"],
            "meeting_id": a["meeting_id"],
            "task": a["task"],
            "assignee": a["assignee"],
            "due_date": a["due_date"],
            "priority": a["priority"],
            "status": a["status"],
            "created_at": a["created_at"]
        }
        for a in action_rows
    ]

    return {
        "id": meeting_row["id"],
        "title": meeting_row["title"],
        "meeting_date": meeting_row["meeting_date"],
        "duration": meeting_row["duration"],
        "raw_transcript": meeting_row["raw_transcript"],
        "summary": meeting_row["summary"],
        "key_topics": json.loads(meeting_row["key_topics"] or "[]"),
        "decisions": json.loads(meeting_row["decisions"] or "[]"),
        "participants": json.loads(meeting_row["participants"] or "[]"),
        "created_at": meeting_row["created_at"],
        "action_items": actions
    }


def delete_meeting(meeting_id):
    """Deletes a meeting and automatically cascades delete to its action items."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM meetings WHERE id = ?", (meeting_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def get_all_action_items(status=None, priority=None):
    """Retrieves all action items across all meetings with meeting title info and optional filters."""
    conn = get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT a.*, m.title AS meeting_title
        FROM action_items a
        JOIN meetings m ON a.meeting_id = m.id
        WHERE 1=1
    """
    params = []
    if status:
        query += " AND a.status = ?"
        params.append(status)
    if priority:
        query += " AND a.priority = ?"
        params.append(priority)

    query += " ORDER BY CASE a.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, a.id DESC"

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()

    return [
        {
            "id": r["id"],
            "meeting_id": r["meeting_id"],
            "meeting_title": r["meeting_title"],
            "task": r["task"],
            "assignee": r["assignee"],
            "due_date": r["due_date"],
            "priority": r["priority"],
            "status": r["status"],
            "created_at": r["created_at"]
        }
        for r in rows
    ]


def add_action_item(meeting_id, task, assignee, due_date="TBD", priority="Medium", status="Pending"):
    """Adds a new action item to a meeting."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO action_items (meeting_id, task, assignee, due_date, priority, status)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (meeting_id, task, assignee, due_date, priority, status))
    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_action_item(action_id, task, assignee, due_date, priority, status):
    """Updates fields of an existing action item."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE action_items
        SET task = ?, assignee = ?, due_date = ?, priority = ?, status = ?
        WHERE id = ?
    """, (task, assignee, due_date, priority, status, action_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def toggle_action_status(action_id, new_status):
    """Quickly toggles action status (e.g., 'Completed', 'In Progress', 'Pending')."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE action_items
        SET status = ?
        WHERE id = ?
    """, (new_status, action_id))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def delete_action_item(action_id):
    """Deletes an action item by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM action_items WHERE id = ?", (action_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0


def get_dashboard_stats():
    """Returns high-level statistics for the dashboard badges."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total_meetings FROM meetings")
    total_meetings = cursor.fetchone()["total_meetings"]

    cursor.execute("SELECT COUNT(*) AS total_actions FROM action_items")
    total_actions = cursor.fetchone()["total_actions"]

    cursor.execute("SELECT COUNT(*) AS completed_actions FROM action_items WHERE status = 'Completed'")
    completed_actions = cursor.fetchone()["completed_actions"]

    cursor.execute("SELECT COUNT(*) AS pending_actions FROM action_items WHERE status = 'Pending'")
    pending_actions = cursor.fetchone()["pending_actions"]

    cursor.execute("SELECT COUNT(*) AS high_priority FROM action_items WHERE priority = 'High' AND status != 'Completed'")
    high_priority = cursor.fetchone()["high_priority"]

    conn.close()
    return {
        "total_meetings": total_meetings,
        "total_actions": total_actions,
        "completed_actions": completed_actions,
        "pending_actions": pending_actions,
        "high_priority": high_priority
    }


# Automatically initialize tables on import
init_db()
