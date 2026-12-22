"""SQLite database layer for the Mentor - Mentee Meeting Tracker."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from typing import Any, Generator, Iterable

DEFAULT_DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mentoring.db")


@contextmanager
def get_connection(
    db_path: str = DEFAULT_DB_PATH,
) -> Generator[sqlite3.Connection, None, None]:
    """Yield a SQLite connection with foreign keys enabled and always close it."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str = DEFAULT_DB_PATH) -> None:
    """Create the mentoring database tables if they do not already exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS mentors (
                mentor_id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                department TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mentees (
                mentee_id INTEGER PRIMARY KEY AUTOINCREMENT,
                mentor_id INTEGER,
                usn TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                semester INTEGER NOT NULL CHECK (semester BETWEEN 1 AND 8),
                FOREIGN KEY (mentor_id) REFERENCES mentors(mentor_id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS meetings (
                meeting_id INTEGER PRIMARY KEY AUTOINCREMENT,
                mentee_id INTEGER NOT NULL,
                meeting_date TEXT NOT NULL,
                discussion_points TEXT NOT NULL,
                action_items TEXT,
                follow_up_date TEXT,
                FOREIGN KEY (mentee_id) REFERENCES mentees(mentee_id) ON DELETE CASCADE
            );
            """
        )


# ---------------------------------------------------------------------------
# Mentor operations
# ---------------------------------------------------------------------------

def add_mentor(name: str, department: str, db_path: str = DEFAULT_DB_PATH) -> int:
    """Register a new mentor and return the new mentor_id."""
    clean_name = name.strip()
    clean_dept = department.strip()
    if not clean_name:
        raise ValueError("Mentor name is required.")
    if not clean_dept:
        raise ValueError("Department is required.")

    with get_connection(db_path) as conn:
        existing = conn.execute(
            """
            SELECT mentor_id FROM mentors
            WHERE LOWER(name) = LOWER(?) AND LOWER(department) = LOWER(?)
            """,
            (clean_name, clean_dept),
        ).fetchone()
        if existing:
            raise ValueError(
                f"Mentor '{clean_name}' in '{clean_dept}' is already registered."
            )

        cursor = conn.execute(
            "INSERT INTO mentors (name, department) VALUES (?, ?)",
            (clean_name, clean_dept),
        )
        return int(cursor.lastrowid)


def get_mentors(db_path: str = DEFAULT_DB_PATH) -> list[dict[str, Any]]:
    """Return all mentors along with their assigned mentee count."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                m.mentor_id,
                m.name,
                m.department,
                COUNT(s.mentee_id) AS mentee_count
            FROM mentors m
            LEFT JOIN mentees s ON m.mentor_id = s.mentor_id
            GROUP BY m.mentor_id, m.name, m.department
            ORDER BY m.name COLLATE NOCASE
            """
        ).fetchall()
        return [dict(row) for row in rows]


def delete_mentor(mentor_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Delete a mentor. Assigned mentees become unassigned (mentor_id = NULL)."""
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM mentors WHERE mentor_id = ?", (mentor_id,))


# ---------------------------------------------------------------------------
# Mentee operations
# ---------------------------------------------------------------------------

def add_mentee(
    usn: str,
    name: str,
    semester: int,
    mentor_id: int | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Register a new mentee and return the new mentee_id."""
    clean_usn = usn.strip().upper()
    clean_name = name.strip()
    if not clean_usn:
        raise ValueError("USN is required.")
    if not clean_name:
        raise ValueError("Mentee name is required.")
    if not isinstance(semester, int) or not (1 <= semester <= 8):
        raise ValueError("Semester must be an integer between 1 and 8.")

    with get_connection(db_path) as conn:
        if mentor_id is not None:
            mentor = conn.execute(
                "SELECT mentor_id FROM mentors WHERE mentor_id = ?",
                (mentor_id,),
            ).fetchone()
            if not mentor:
                raise ValueError(f"Mentor ID {mentor_id} does not exist.")

        try:
            cursor = conn.execute(
                """
                INSERT INTO mentees (mentor_id, usn, name, semester)
                VALUES (?, ?, ?, ?)
                """,
                (mentor_id, clean_usn, clean_name, semester),
            )
            return int(cursor.lastrowid)
        except sqlite3.IntegrityError as exc:
            raise ValueError(f"A mentee with USN '{clean_usn}' already exists.") from exc


def get_mentees(
    only_unassigned: bool = False,
    mentor_id: int | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Return mentees joined with their assigned mentor's name and department."""
    query = """
        SELECT
            s.mentee_id,
            s.mentor_id,
            s.usn,
            s.name,
            s.semester,
            m.name AS mentor_name,
            m.department AS mentor_department
        FROM mentees s
        LEFT JOIN mentors m ON s.mentor_id = m.mentor_id
    """
    conditions: list[str] = []
    params: list[Any] = []

    if only_unassigned:
        conditions.append("s.mentor_id IS NULL")
    elif mentor_id is not None:
        conditions.append("s.mentor_id = ?")
        params.append(mentor_id)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY s.semester, s.name COLLATE NOCASE"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def assign_mentees_to_mentor(
    mentor_id: int,
    mentee_ids: Iterable[int],
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Assign one or more mentees to the specified mentor. Returns updated row count."""
    ids = list(dict.fromkeys(mentee_ids))
    if not ids:
        raise ValueError("Select at least one mentee to assign.")

    with get_connection(db_path) as conn:
        mentor = conn.execute(
            "SELECT mentor_id FROM mentors WHERE mentor_id = ?",
            (mentor_id,),
        ).fetchone()
        if not mentor:
            raise ValueError(f"Mentor ID {mentor_id} does not exist.")

        placeholders = ",".join("?" for _ in ids)
        cursor = conn.execute(
            f"UPDATE mentees SET mentor_id = ? WHERE mentee_id IN ({placeholders})",
            [mentor_id, *ids],
        )
        return int(cursor.rowcount)


def unassign_mentee(mentee_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Remove the mentor assignment from a mentee."""
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE mentees SET mentor_id = NULL WHERE mentee_id = ?",
            (mentee_id,),
        )


def delete_mentee(mentee_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Delete a mentee and cascade-delete their associated meeting records."""
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM mentees WHERE mentee_id = ?", (mentee_id,))


# ---------------------------------------------------------------------------
# Meeting operations
# ---------------------------------------------------------------------------

def add_meeting(
    mentee_id: int,
    meeting_date: str,
    discussion_points: str,
    action_items: str = "",
    follow_up_date: str | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> int:
    """Record a mentoring meeting and return the new meeting_id."""
    clean_discussion = discussion_points.strip()
    clean_actions = action_items.strip()
    clean_meeting_date = meeting_date.strip()
    clean_follow_up = follow_up_date.strip() if follow_up_date else None

    if not clean_meeting_date:
        raise ValueError("Meeting date is required.")
    if not clean_discussion:
        raise ValueError("Discussion points are required.")

    with get_connection(db_path) as conn:
        mentee = conn.execute(
            "SELECT mentee_id FROM mentees WHERE mentee_id = ?",
            (mentee_id,),
        ).fetchone()
        if not mentee:
            raise ValueError(f"Mentee ID {mentee_id} does not exist.")

        cursor = conn.execute(
            """
            INSERT INTO meetings (
                mentee_id, meeting_date, discussion_points, action_items, follow_up_date
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                mentee_id,
                clean_meeting_date,
                clean_discussion,
                clean_actions,
                clean_follow_up,
            ),
        )
        return int(cursor.lastrowid)


def get_meetings(
    mentor_id: int | None = None,
    mentee_id: int | None = None,
    db_path: str = DEFAULT_DB_PATH,
) -> list[dict[str, Any]]:
    """Return meetings joined with mentee and mentor metadata."""
    query = """
        SELECT
            mt.meeting_id,
            mt.mentee_id,
            s.usn,
            s.name AS mentee_name,
            s.semester,
            s.mentor_id,
            m.name AS mentor_name,
            m.department AS mentor_department,
            mt.meeting_date,
            mt.discussion_points,
            mt.action_items,
            mt.follow_up_date
        FROM meetings mt
        JOIN mentees s ON mt.mentee_id = s.mentee_id
        LEFT JOIN mentors m ON s.mentor_id = m.mentor_id
    """
    conditions: list[str] = []
    params: list[Any] = []

    if mentor_id is not None:
        conditions.append("s.mentor_id = ?")
        params.append(mentor_id)
    if mentee_id is not None:
        conditions.append("mt.mentee_id = ?")
        params.append(mentee_id)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY mt.meeting_date DESC, mt.meeting_id DESC"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return [dict(row) for row in rows]


def delete_meeting(meeting_id: int, db_path: str = DEFAULT_DB_PATH) -> None:
    """Delete a meeting record by ID."""
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM meetings WHERE meeting_id = ?", (meeting_id,))


# ---------------------------------------------------------------------------
# Summary & optional sample data
# ---------------------------------------------------------------------------

def get_dashboard_stats(db_path: str = DEFAULT_DB_PATH) -> dict[str, int]:
    """Return high-level counts for the dashboard."""
    with get_connection(db_path) as conn:
        total_mentors = conn.execute("SELECT COUNT(*) FROM mentors").fetchone()[0]
        total_mentees = conn.execute("SELECT COUNT(*) FROM mentees").fetchone()[0]
        unassigned_mentees = conn.execute(
            "SELECT COUNT(*) FROM mentees WHERE mentor_id IS NULL"
        ).fetchone()[0]
        total_meetings = conn.execute("SELECT COUNT(*) FROM meetings").fetchone()[0]
        return {
            "total_mentors": int(total_mentors),
            "total_mentees": int(total_mentees),
            "assigned_mentees": int(total_mentees - unassigned_mentees),
            "unassigned_mentees": int(unassigned_mentees),
            "total_meetings": int(total_meetings),
        }


def seed_sample_data(db_path: str = DEFAULT_DB_PATH) -> dict[str, int]:
    """Populate realistic sample records if the database is empty."""
    init_db(db_path)
    stats = get_dashboard_stats(db_path)
    if stats["total_mentors"] > 0 or stats["total_mentees"] > 0:
        return {"mentors": 0, "mentees": 0, "meetings": 0}

    m1 = add_mentor("Dr. Priya Nair", "Computer Science", db_path)
    m2 = add_mentor("Prof. Rajesh Kulkarni", "Information Science", db_path)
    add_mentor("Dr. Ananya Rao", "Electronics & Communication", db_path)

    s1 = add_mentee("1MS22CS001", "Aarav Sharma", 6, m1, db_path)
    s2 = add_mentee("1MS22CS014", "Diya Menon", 6, m1, db_path)
    s3 = add_mentee("1MS23IS009", "Karthik Verma", 4, m2, db_path)
    add_mentee("1MS23IS022", "Sneha Patil", 4, None, db_path)
    add_mentee("1MS24EC011", "Rohan Desai", 2, None, db_path)

    add_meeting(
        mentee_id=s1,
        meeting_date="2026-12-10",
        discussion_points="Reviewed mini-project architecture and attendance record.",
        action_items="Finalize ER diagram and submit sprint 1 backlog.",
        follow_up_date="2026-12-24",
        db_path=db_path,
    )
    add_meeting(
        mentee_id=s2,
        meeting_date="2026-12-12",
        discussion_points="Discussed elective selection and internship preparation.",
        action_items="Complete resume draft and apply to 3 target roles.",
        follow_up_date="2026-12-28",
        db_path=db_path,
    )
    add_meeting(
        mentee_id=s3,
        meeting_date="2026-12-15",
        discussion_points="Flagged low score in DBMS internals; planned study schedule.",
        action_items="Practice SQL normalization exercises and attend remedial lab.",
        follow_up_date="2026-12-22",
        db_path=db_path,
    )

    return {"mentors": 3, "mentees": 5, "meetings": 3}
