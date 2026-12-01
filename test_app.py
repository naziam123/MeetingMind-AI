"""
test_app.py - Comprehensive Unit & Integration Test Suite
Verifies database CRUD, AI extraction, and Flask REST endpoints.
"""

import unittest
import json
import os
import database
from app import app


class TestMeetingTracker(unittest.TestCase):

    def setUp(self):
        """Set up Flask test client and ensure test database exists."""
        self.client = app.test_client()
        self.client.testing = True

    def test_01_database_init(self):
        """Verify database tables and initial statistics."""
        stats = database.get_dashboard_stats()
        self.assertIn("total_meetings", stats)
        self.assertIn("total_actions", stats)
        self.assertIn("completed_actions", stats)

    def test_02_samples_endpoint(self):
        """Verify sample meetings are loaded correctly."""
        response = self.client.get("/api/samples")
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertGreater(len(data), 0)
        self.assertIn("AMI Corpus", data[0]["title"])

    def test_03_analyze_endpoint(self):
        """Verify meeting analysis and database storage."""
        payload = {
            "title": "Test Sprint Planning",
            "duration": "15 mins",
            "summary_style": "concise",
            "transcript": "Lead: Let's finalize the release for Friday.\nDev: I will deploy the hotfix by tomorrow 5 PM."
        }
        response = self.client.post("/api/analyze", data=payload)
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertTrue(data["success"])
        self.assertIn("meeting", data)
        self.assertEqual(data["meeting"]["title"], "Test Sprint Planning")
        self.assertGreater(len(data["meeting"]["action_items"]), 0)

        # Store meeting ID for subsequent tests
        self.__class__.created_meeting_id = data["meeting"]["id"]

    def test_04_meeting_retrieval(self):
        """Verify fetching meetings and meeting by ID."""
        meeting_id = getattr(self.__class__, "created_meeting_id", 1)
        response = self.client.get(f"/api/meetings/{meeting_id}")
        self.assertEqual(response.status_code, 200)
        meeting = json.loads(response.data)
        self.assertEqual(meeting["id"], meeting_id)
        self.assertIn("summary", meeting)
        self.assertIn("action_items", meeting)

    def test_05_action_crud(self):
        """Verify creating, updating, toggling, and deleting an action item."""
        meeting_id = getattr(self.__class__, "created_meeting_id", 1)

        # 1. Add action item
        new_action_payload = {
            "meeting_id": meeting_id,
            "task": "Write test cases for authentication module",
            "assignee": "Alex",
            "due_date": "Next Monday",
            "priority": "High",
            "status": "Pending"
        }
        res_create = self.client.post("/api/actions", json=new_action_payload)
        self.assertEqual(res_create.status_code, 201)
        action_id = json.loads(res_create.data)["action_id"]

        # 2. Toggle status to Completed
        res_toggle = self.client.patch(f"/api/actions/{action_id}/status", json={"status": "Completed"})
        self.assertEqual(res_toggle.status_code, 200)

        # 3. Update action item details
        res_update = self.client.put(f"/api/actions/{action_id}", json={
            "task": "Updated: Write all test cases",
            "assignee": "Alex Smith",
            "due_date": "Next Tuesday",
            "priority": "Medium",
            "status": "Completed"
        })
        self.assertEqual(res_update.status_code, 200)

        # 4. Delete action item
        res_delete = self.client.delete(f"/api/actions/{action_id}")
        self.assertEqual(res_delete.status_code, 200)

    def test_06_exports(self):
        """Verify export routes for Markdown, JSON, and CSV."""
        meeting_id = getattr(self.__class__, "created_meeting_id", 1)

        # Export Markdown
        res_md = self.client.get(f"/api/export/{meeting_id}/md")
        self.assertEqual(res_md.status_code, 200)
        self.assertIn("Executive Summary", res_md.data.decode("utf-8"))

        # Export JSON
        res_json = self.client.get(f"/api/export/{meeting_id}/json")
        self.assertEqual(res_json.status_code, 200)
        data = json.loads(res_json.data)
        self.assertEqual(data["id"], meeting_id)

        # Export CSV
        res_csv = self.client.get(f"/api/export/{meeting_id}/csv")
        self.assertEqual(res_csv.status_code, 200)
        self.assertIn("Meeting Title", res_csv.data.decode("utf-8"))

    def test_07_datasets_and_evaluation(self):
        """Verify benchmark datasets, Whisper specs, and live benchmark evaluation."""
        # 1. Fetch benchmark datasets
        res_ds = self.client.get("/api/datasets")
        self.assertEqual(res_ds.status_code, 200)
        datasets = json.loads(res_ds.data)
        self.assertGreater(len(datasets), 0)
        self.assertTrue(any("AMI" in d["corpus"] for d in datasets))
        self.assertTrue(any("MeetingBank" in d["corpus"] for d in datasets))

        # 2. Whisper pre-training specs
        res_wh = self.client.get("/api/datasets/whisper-info")
        self.assertEqual(res_wh.status_code, 200)
        whisper_info = json.loads(res_wh.data)
        self.assertEqual(whisper_info["total_training_hours"], 680000)

        # 3. Fine-tuning dataset download
        res_ft = self.client.get("/api/datasets/download/finetune")
        self.assertEqual(res_ft.status_code, 200)
        self.assertIn("messages", res_ft.data.decode("utf-8"))

        # 4. Live evaluation on AMI benchmark
        eval_payload = {"dataset_id": "AMI-ES2002a"}
        res_eval = self.client.post("/api/datasets/evaluate", json=eval_payload)
        self.assertEqual(res_eval.status_code, 200)
        eval_data = json.loads(res_eval.data)
        self.assertTrue(eval_data["success"])
        first_res = eval_data["results"][0]
        self.assertIn("rouge_1", first_res["metrics"])
        self.assertIn("action_items", first_res["metrics"])


if __name__ == "__main__":
    unittest.main()
