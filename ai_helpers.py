"""Deterministic, on-device AI helper utilities for MentorSync AI.

These helpers provide smart mentor matching, meeting note summarization,
academic risk detection, and live Q&A over SQLite records without requiring
any external API keys.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

BRANCH_CODE_TO_DEPT: dict[str, str] = {
    "CS": "Computer Science",
    "IS": "Information Science",
    "EC": "Electronics & Communication",
    "EE": "Electrical & Electronics",
    "ME": "Mechanical Engineering",
    "CV": "Civil Engineering",
    "AI": "Artificial Intelligence & ML",
    "DS": "Data Science",
}

MESSY_NOTE_SAMPLE = (
    "Met with student today regarding low attendance (64%) in DBMS and missed "
    "internal assignment 2. Student feels overwhelmed balancing hackathon prep and "
    "labs. Agreed to submit pending assignment by Friday, attend remedial DBMS "
    "session next week, and share updated weekly study plan before next check-in."
)

_HIGH_RISK_WORDS = (
    "low score",
    "low attendance",
    "failed",
    "failing",
    "backlog",
    "missed",
    "overwhelmed",
    "absent",
    "flagged",
    "stressed",
    "drop",
    "warning",
    "struggling",
    "at risk",
)

_MEDIUM_RISK_WORDS = (
    "behind",
    "delay",
    "pending",
    "concern",
    "needs",
    "improve",
    "remedial",
    "revision",
    "confusion",
    "slow",
)

_ACTION_TRIGGER_RE = re.compile(
    r"(submit|attend|complete|finalize|practice|prepare|share|review|apply|"
    r"schedule|meet|revise|update|finish|send|follow)",
    re.IGNORECASE,
)

_ACTION_LEAD_RE = re.compile(
    r"^(agreed to|student agreed to|plan to|action items?:?)\s*",
    re.IGNORECASE,
)


def infer_department_from_usn(usn: str) -> str | None:
    """Infer a department name from standard USN branch codes (e.g., 1MS23CS045)."""
    upper = (usn or "").strip().upper()
    match = re.search(r"([A-Z]{2})(?=\d{3})", upper)
    if match and match.group(1) in BRANCH_CODE_TO_DEPT:
        return BRANCH_CODE_TO_DEPT[match.group(1)]
    for code, dept in BRANCH_CODE_TO_DEPT.items():
        if code in upper:
            return dept
    return None


def suggest_mentor_assignments(
    mentors: list[dict[str, Any]],
    mentees: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Suggest balanced mentor assignments for all unassigned mentees.

    Prioritizes mentors in the same inferred department, then selects the
    mentor with the lowest current (projected) mentee count.
    """
    unassigned = [s for s in mentees if s.get("mentor_id") is None]
    if not unassigned or not mentors:
        return []

    load_map: dict[int, int] = {
        int(m["mentor_id"]): int(m.get("mentee_count", 0)) for m in mentors
    }
    if all(v == 0 for v in load_map.values()):
        for s in mentees:
            mid = s.get("mentor_id")
            if mid is not None and int(mid) in load_map:
                load_map[int(mid)] += 1

    suggestions: list[dict[str, Any]] = []
    for student in unassigned:
        inferred_dept = infer_department_from_usn(str(student.get("usn", "")))
        dept_matches = (
            [m for m in mentors if m["department"].strip().lower() == inferred_dept.lower()]
            if inferred_dept
            else []
        )
        pool = dept_matches if dept_matches else mentors
        chosen = min(pool, key=lambda m: (load_map[int(m["mentor_id"])], m["name"].lower()))
        chosen_id = int(chosen["mentor_id"])
        prev_load = load_map[chosen_id]
        load_map[chosen_id] = prev_load + 1

        if dept_matches:
            reason = f"Branch match ({inferred_dept}) · lowest load ({prev_load} mentees)"
            confidence = 94
        else:
            reason = f"Cross-dept load balance · lowest load ({prev_load} mentees)"
            confidence = 76

        suggestions.append(
            {
                "mentee_id": int(student["mentee_id"]),
                "mentee_name": student["name"],
                "usn": student["usn"],
                "semester": student["semester"],
                "mentor_id": chosen_id,
                "mentor_name": chosen["name"],
                "mentor_department": chosen["department"],
                "confidence": confidence,
                "reason": reason,
            }
        )
    return suggestions


def detect_risk_level(text: str) -> dict[str, Any]:
    """Detect academic/engagement risk level from meeting note text."""
    lower = (text or "").lower()
    high_hits = [w for w in _HIGH_RISK_WORDS if w in lower]
    med_hits = [w for w in _MEDIUM_RISK_WORDS if w in lower]

    if (
        len(high_hits) >= 2
        or "low attendance" in lower
        or "failed" in lower
        or "backlog" in lower
    ):
        return {"level": "High", "color": "#ef4444", "hits": (high_hits + med_hits)[:3]}
    if len(high_hits) == 1 or len(med_hits) >= 1:
        return {"level": "Medium", "color": "#f59e0b", "hits": (high_hits + med_hits)[:3]}
    return {"level": "Low", "color": "#10b981", "hits": ["on track"]}


def summarize_meeting_note(
    raw_text: str,
    base_date: date | None = None,
) -> dict[str, Any]:
    """Extract summary, bulleted action items, risk tag, and follow-up date."""
    clean = (raw_text or "").strip()
    if not clean:
        raise ValueError("Paste some raw meeting notes first.")

    today = base_date or date.today()
    risk = detect_risk_level(clean)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", clean) if s.strip()]

    extracted_actions: list[str] = []
    for sentence in sentences:
        if re.search(r"(agreed to|will|need to|should|must|plan to|action)", sentence, re.I) or (
            _ACTION_TRIGGER_RE.search(sentence)
        ):
            trimmed = _ACTION_LEAD_RE.sub("", sentence).strip().rstrip(".")
            if len(trimmed) > 10 and not re.match(r"^met with\b", trimmed, re.I):
                extracted_actions.append(trimmed[0].upper() + trimmed[1:])

    summary = " ".join(sentences[:2]) if sentences else clean
    action_items = (
        "\n".join(f"• {item}" for item in extracted_actions)
        if extracted_actions
        else "• Share brief progress update prior to next check-in."
    )

    follow_days = 7 if risk["level"] == "High" else 10 if risk["level"] == "Medium" else 14
    follow_up_date = today + timedelta(days=follow_days)

    return {
        "summary": summary,
        "action_items": action_items,
        "risk_level": risk["level"],
        "risk_color": risk["color"],
        "risk_hits": risk["hits"],
        "follow_up_date": follow_up_date,
    }


def answer_copilot_query(
    question: str,
    mentors: list[dict[str, Any]],
    mentees: list[dict[str, Any]],
    meetings: list[dict[str, Any]],
    today_str: str | None = None,
) -> str:
    """Answer natural-language questions using live records from mentoring.db."""
    today = today_str or date.today().isoformat()
    q = (question or "").strip().lower()
    mentee_map = {int(s["mentee_id"]): s for s in mentees}

    if any(k in q for k in ("due", "today", "follow")):
        due = [m for m in meetings if m.get("follow_up_date") and m["follow_up_date"] <= today]
        upcoming = [m for m in meetings if m.get("follow_up_date") and m["follow_up_date"] > today]
        if not due and not upcoming:
            return "There are currently no scheduled follow-ups in `mentoring.db`."
        lines: list[str] = []
        if due:
            lines.append(f"**Due on/before {today}:**")
            for m in sorted(due, key=lambda x: x["follow_up_date"]):
                student = mentee_map.get(int(m["mentee_id"]), {})
                lines.append(
                    f"- **{student.get('name', 'Mentee')}** (`{student.get('usn', '')}`) — "
                    f"{m.get('action_items') or m.get('discussion_points')}"
                )
        if upcoming:
            if lines:
                lines.append("")
            lines.append("**Upcoming:**")
            for m in sorted(upcoming, key=lambda x: x["follow_up_date"]):
                student = mentee_map.get(int(m["mentee_id"]), {})
                lines.append(
                    f"- **{m['follow_up_date']}** — {student.get('name', 'Mentee')} "
                    f"({m.get('action_items') or 'check-in'})"
                )
        return "\n".join(lines)

    if "unassigned" in q or "assign" in q or "match" in q:
        recs = suggest_mentor_assignments(mentors, mentees)
        if not recs:
            return "Every registered mentee is currently assigned to a faculty mentor!"
        lines = [f"Found **{len(recs)} unassigned mentee(s)** with recommended pairings:"]
        for r in recs:
            lines.append(
                f"- **{r['mentee_name']}** (`{r['usn']}`) → **{r['mentor_name']}** "
                f"({r['confidence']}% match — {r['reason']})"
            )
        lines.append("\nOpen **2. Assign Mentees** and click **Apply All AI Assignments** to save.")
        return "\n".join(lines)

    if any(k in q for k in ("workload", "load", "balance")):
        if not mentors:
            return "No faculty mentors are registered yet."
        sorted_mentors = sorted(
            mentors,
            key=lambda m: int(m.get("mentee_count", 0)),
            reverse=True,
        )
        max_load = int(sorted_mentors[0].get("mentee_count", 0))
        min_load = int(sorted_mentors[-1].get("mentee_count", 0))
        lines = ["**Mentor Workload Breakdown:**"]
        for m in sorted_mentors:
            lines.append(
                f"- **{m['name']}** ({m['department']}): {m.get('mentee_count', 0)} mentee(s)"
            )
        if max_load - min_load <= 1:
            lines.append("\nDistribution is **well balanced**.")
        else:
            lines.append(
                f"\nSpread is **{max_load - min_load} mentees** — route new students to "
                f"**{sorted_mentors[-1]['name']}**."
            )
        return "\n".join(lines)

    if any(k in q for k in ("risk", "concern", "flag")):
        flagged = []
        for m in meetings:
            risk = detect_risk_level(
                f"{m.get('discussion_points', '')} {m.get('action_items', '')}"
            )
            if risk["level"] != "Low":
                flagged.append((m, risk))
        if not flagged:
            return "No high- or medium-risk meeting notes detected right now."
        lines = [f"**Flagged Meeting Records ({len(flagged)}):**"]
        for m, risk in flagged:
            student = mentee_map.get(int(m["mentee_id"]), {})
            lines.append(
                f"- **{student.get('name', 'Mentee')}** (`{risk['level']} Risk`) — "
                f"{m.get('discussion_points', '')}"
            )
        return "\n".join(lines)

    if any(k in q for k in ("draft", "message", "email", "check-in")):
        if not mentees:
            return "Register a mentee first so I can draft a check-in message."
        target = next(
            (s for s in mentees if s["name"].split()[0].lower() in q),
            mentees[0],
        )
        related = [m for m in meetings if int(m["mentee_id"]) == int(target["mentee_id"])]
        last = related[0] if related else None
        first_name = target["name"].split()[0]
        action_clause = (
            f" on your action item (*{last['action_items']}*)"
            if last and last.get("action_items")
            else ""
        )
        date_clause = (
            f" on **{last['follow_up_date']}**"
            if last and last.get("follow_up_date")
            else ""
        )
        return (
            f"**Draft Check-in Message for {target['name']}:**\n\n"
            f"> Hi {first_name}, checking in{action_clause}. Please share a quick update "
            f"before our next mentoring session{date_clause}. Let me know if anything is blocking you!"
        )

    unassigned_count = sum(1 for s in mentees if s.get("mentor_id") is None)
    due_today = sum(1 for m in meetings if m.get("follow_up_date") == today)
    return (
        f"Currently `mentoring.db` holds **{len(mentors)} mentors**, **{len(mentees)} mentees** "
        f"({unassigned_count} unassigned), and **{len(meetings)} meetings** "
        f"({due_today} follow-up(s) due today).\n\n"
        "Try asking: *Due today?*, *Which mentees are unassigned?*, "
        "*Workload balance*, *Flag at-risk students*, or *Draft message for Aarav*."
    )
