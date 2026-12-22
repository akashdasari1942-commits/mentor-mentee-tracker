"""Unit tests for the deterministic MentorSync AI helpers."""

from __future__ import annotations

import os
import sys
import unittest
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import ai_helpers as ai


class TestAiHelpers(unittest.TestCase):
    def test_infer_department_from_usn(self) -> None:
        self.assertEqual(ai.infer_department_from_usn("1MS23CS045"), "Computer Science")
        self.assertEqual(ai.infer_department_from_usn("1ms23is009"), "Information Science")
        self.assertEqual(
            ai.infer_department_from_usn("1MS24EC011"),
            "Electronics & Communication",
        )
        self.assertIsNone(ai.infer_department_from_usn("UNKNOWN123"))

    def test_suggest_mentor_assignments_prefers_branch_and_low_load(self) -> None:
        mentors = [
            {"mentor_id": 1, "name": "Dr. A", "department": "Computer Science", "mentee_count": 2},
            {"mentor_id": 2, "name": "Dr. B", "department": "Computer Science", "mentee_count": 0},
            {"mentor_id": 3, "name": "Dr. C", "department": "Information Science", "mentee_count": 1},
        ]
        mentees = [
            {"mentee_id": 10, "mentor_id": None, "usn": "1MS23CS010", "name": "S1", "semester": 4},
            {"mentee_id": 11, "mentor_id": None, "usn": "1MS23IS020", "name": "S2", "semester": 4},
            {"mentee_id": 12, "mentor_id": 3, "usn": "1MS23IS001", "name": "Already Assigned", "semester": 4},
        ]
        recs = ai.suggest_mentor_assignments(mentors, mentees)
        self.assertEqual(len(recs), 2)
        by_usn = {r["usn"]: r for r in recs}
        self.assertEqual(by_usn["1MS23CS010"]["mentor_id"], 2)
        self.assertEqual(by_usn["1MS23CS010"]["confidence"], 94)
        self.assertEqual(by_usn["1MS23IS020"]["mentor_id"], 3)

    def test_detect_risk_and_summarize_note(self) -> None:
        result = ai.summarize_meeting_note(ai.MESSY_NOTE_SAMPLE, base_date=date(2026, 12, 22))
        self.assertEqual(result["risk_level"], "High")
        self.assertEqual(result["follow_up_date"], date(2026, 12, 29))
        self.assertIn("•", result["action_items"])
        self.assertIn("low attendance", result["summary"].lower())

        low = ai.detect_risk_level("Great progress on capstone prototype and steady attendance.")
        self.assertEqual(low["level"], "Low")

    def test_copilot_queries(self) -> None:
        mentors = [
            {"mentor_id": 1, "name": "Dr. Priya Nair", "department": "Computer Science", "mentee_count": 1},
        ]
        mentees = [
            {"mentee_id": 1, "mentor_id": 1, "usn": "1MS22CS001", "name": "Aarav Sharma", "semester": 6},
            {"mentee_id": 2, "mentor_id": None, "usn": "1MS22CS099", "name": "Sneha Patil", "semester": 6},
        ]
        meetings = [
            {
                "meeting_id": 1,
                "mentee_id": 1,
                "meeting_date": "2026-12-15",
                "discussion_points": "Flagged low score in DBMS internals.",
                "action_items": "Attend remedial lab.",
                "follow_up_date": "2026-12-22",
            }
        ]
        self.assertIn("Aarav Sharma", ai.answer_copilot_query("due today?", mentors, mentees, meetings, "2026-12-22"))
        self.assertIn("Sneha Patil", ai.answer_copilot_query("unassigned mentees", mentors, mentees, meetings, "2026-12-22"))
        self.assertIn("High Risk", ai.answer_copilot_query("flag at-risk students", mentors, mentees, meetings, "2026-12-22"))
        self.assertIn("Hi Aarav", ai.answer_copilot_query("draft message for Aarav", mentors, mentees, meetings, "2026-12-22"))


if __name__ == "__main__":
    unittest.main()
