"""Unit tests for the SQLite database layer."""

from __future__ import annotations

import contextlib
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import database as db


class TestMentoringDatabase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "mentoring.db")
        db.init_db(self.db_path)

    def tearDown(self) -> None:
        self.tmp_dir.cleanup()

    def test_schema_tables_and_columns(self) -> None:
        expected = {
            "mentors": ["mentor_id", "name", "department"],
            "mentees": ["mentee_id", "mentor_id", "usn", "name", "semester"],
            "meetings": [
                "meeting_id",
                "mentee_id",
                "meeting_date",
                "discussion_points",
                "action_items",
                "follow_up_date",
            ],
        }
        with contextlib.closing(sqlite3.connect(self.db_path)) as conn:
            for table, expected_cols in expected.items():
                cols = [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]
                self.assertEqual(cols, expected_cols, f"Mismatch in table '{table}'")

    def test_register_mentor_and_duplicate_check(self) -> None:
        mentor_id = db.add_mentor("Dr. Priya Nair", "Computer Science", self.db_path)
        self.assertGreater(mentor_id, 0)

        mentors = db.get_mentors(self.db_path)
        self.assertEqual(len(mentors), 1)
        self.assertEqual(mentors[0]["name"], "Dr. Priya Nair")
        self.assertEqual(mentors[0]["department"], "Computer Science")

        with self.assertRaises(ValueError):
            db.add_mentor("dr. priya nair", "computer science", self.db_path)

    def test_register_mentee_and_unique_usn(self) -> None:
        mentee_id = db.add_mentee("1ms23cs001", "Aarav Sharma", 5, None, self.db_path)
        self.assertGreater(mentee_id, 0)

        mentees = db.get_mentees(db_path=self.db_path)
        self.assertEqual(len(mentees), 1)
        self.assertEqual(mentees[0]["usn"], "1MS23CS001")
        self.assertIsNone(mentees[0]["mentor_id"])

        with self.assertRaises(ValueError):
            db.add_mentee("1MS23CS001", "Duplicate Student", 5, None, self.db_path)

        with self.assertRaises(ValueError):
            db.add_mentee("1MS23CS002", "Bad Semester", 9, None, self.db_path)

    def test_assign_reassign_and_unassign_mentees(self) -> None:
        m1 = db.add_mentor("Dr. Priya Nair", "Computer Science", self.db_path)
        m2 = db.add_mentor("Prof. Rajesh Kulkarni", "Information Science", self.db_path)
        s1 = db.add_mentee("1MS23CS001", "Aarav Sharma", 5, None, self.db_path)
        s2 = db.add_mentee("1MS23CS002", "Diya Menon", 5, None, self.db_path)

        updated = db.assign_mentees_to_mentor(m1, [s1, s2], self.db_path)
        self.assertEqual(updated, 2)
        self.assertEqual(len(db.get_mentees(mentor_id=m1, db_path=self.db_path)), 2)
        self.assertEqual(len(db.get_mentees(only_unassigned=True, db_path=self.db_path)), 0)

        # Reassign one mentee to second mentor
        db.assign_mentees_to_mentor(m2, [s2], self.db_path)
        self.assertEqual(len(db.get_mentees(mentor_id=m1, db_path=self.db_path)), 1)
        self.assertEqual(len(db.get_mentees(mentor_id=m2, db_path=self.db_path)), 1)

        # Unassign mentee
        db.unassign_mentee(s1, self.db_path)
        self.assertEqual(len(db.get_mentees(only_unassigned=True, db_path=self.db_path)), 1)

    def test_delete_mentor_sets_mentee_unassigned(self) -> None:
        m1 = db.add_mentor("Dr. Ananya Rao", "ECE", self.db_path)
        s1 = db.add_mentee("1MS24EC001", "Rohan Desai", 2, m1, self.db_path)
        db.delete_mentor(m1, self.db_path)

        mentees = db.get_mentees(db_path=self.db_path)
        self.assertEqual(len(mentees), 1)
        self.assertEqual(mentees[0]["mentee_id"], s1)
        self.assertIsNone(mentees[0]["mentor_id"])

    def test_record_and_cascade_delete_meeting(self) -> None:
        m1 = db.add_mentor("Dr. Priya Nair", "CS", self.db_path)
        s1 = db.add_mentee("1MS23CS010", "Sneha Patil", 4, m1, self.db_path)
        meeting_id = db.add_meeting(
            mentee_id=s1,
            meeting_date="2026-12-20",
            discussion_points="Discussed project milestone.",
            action_items="Submit prototype.",
            follow_up_date="2026-12-27",
            db_path=self.db_path,
        )
        self.assertGreater(meeting_id, 0)
        meetings = db.get_meetings(mentor_id=m1, db_path=self.db_path)
        self.assertEqual(len(meetings), 1)

        db.delete_mentee(s1, self.db_path)
        self.assertEqual(len(db.get_meetings(db_path=self.db_path)), 0)

    def test_seed_sample_data_runs_once(self) -> None:
        first = db.seed_sample_data(self.db_path)
        self.assertEqual(first, {"mentors": 3, "mentees": 5, "meetings": 3})

        second = db.seed_sample_data(self.db_path)
        self.assertEqual(second, {"mentors": 0, "mentees": 0, "meetings": 0})


if __name__ == "__main__":
    unittest.main()
