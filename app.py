"""MentorSync AI — Polished Streamlit UI for the Mentor - Mentee Meeting Tracker."""

from __future__ import annotations

import html
import json
from datetime import date, datetime

import pandas as pd
import streamlit as st

import ai_helpers as ai
import database as db

st.set_page_config(
    page_title="MentorSync AI — Mentor-Mentee Tracker",
    page_icon="🎓",
    layout="wide",
)

# Ensure mentoring.db and required tables exist on startup.
db.init_db()

COMMON_DEPARTMENTS = [
    "Computer Science",
    "Information Science",
    "Electronics & Communication",
    "Electrical & Electronics",
    "Mechanical Engineering",
    "Civil Engineering",
    "Artificial Intelligence & ML",
    "Data Science",
]

NAV_OPTIONS = [
    "Dashboard",
    "1. Register Mentors & Mentees",
    "2. Assign Mentees",
    "3. Meetings & Follow-ups",
    "4. AI Copilot & Live DB",
]

CUSTOM_CSS = """
<style>
.ms-hero {
    background: linear-gradient(135deg, rgba(99,102,241,0.14), rgba(168,85,247,0.12), rgba(16,185,129,0.08));
    border: 1px solid rgba(99,102,241,0.28);
    border-radius: 16px;
    padding: 1.15rem 1.4rem;
    margin-bottom: 1rem;
}
.ms-hero-title {
    font-size: 1.65rem;
    font-weight: 700;
    letter-spacing: -0.02em;
    margin: 0;
}
.ms-hero-sub {
    font-size: 0.9rem;
    opacity: 0.82;
    margin: 0.25rem 0 0 0;
}
.ms-pill {
    display: inline-block;
    padding: 0.16rem 0.65rem;
    border-radius: 999px;
    font-size: 0.74rem;
    font-weight: 600;
    border: 1px solid rgba(99,102,241,0.38);
    background: rgba(99,102,241,0.12);
    color: #6366f1;
    margin-left: 0.45rem;
    vertical-align: middle;
}
.ms-ai-banner {
    background: linear-gradient(135deg, rgba(99,102,241,0.10), rgba(168,85,247,0.08));
    border: 1px solid rgba(99,102,241,0.32);
    border-radius: 14px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.75rem;
}
.ms-kpi {
    border: 1px solid rgba(148,163,184,0.32);
    border-radius: 14px;
    padding: 0.9rem 1rem;
    background: rgba(148,163,184,0.05);
}
.ms-kpi-label {
    font-size: 0.78rem;
    opacity: 0.75;
    margin-bottom: 0.25rem;
}
.ms-kpi-value {
    font-size: 1.7rem;
    font-weight: 700;
    line-height: 1.15;
}
.ms-kpi-sub {
    font-size: 0.74rem;
    font-weight: 600;
    margin-top: 0.25rem;
}
.ms-card {
    border: 1px solid rgba(148,163,184,0.28);
    border-radius: 12px;
    padding: 0.85rem 1rem;
    margin-bottom: 0.65rem;
    background: rgba(148,163,184,0.04);
}
.ms-risk-pill {
    display: inline-block;
    padding: 0.14rem 0.55rem;
    border-radius: 999px;
    font-size: 0.72rem;
    font-weight: 600;
}
</style>
"""


def inject_styles() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def navigate_to(page_name: str) -> None:
    st.session_state["pending_nav"] = page_name
    st.rerun()


def format_mentor_label(mentor: dict) -> str:
    return f"{mentor['name']} ({mentor['department']}) — ID #{mentor['mentor_id']}"


def format_mentee_label(mentee: dict) -> str:
    status = (
        f"Mentor: {mentee['mentor_name']}"
        if mentee["mentor_name"]
        else "Unassigned"
    )
    return f"{mentee['name']} ({mentee['usn']}, Sem {mentee['semester']}) — {status}"


def render_hero(title: str, subtitle: str, badge: str = "AI-Enhanced") -> None:
    st.markdown(
        f"""
        <div class="ms-hero">
            <h1 class="ms-hero-title">
                {html.escape(title)}
                <span class="ms-pill">✦ {html.escape(badge)}</span>
            </h1>
            <p class="ms-hero-sub">{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: int | str, subtitle: str, color: str) -> None:
    st.markdown(
        f"""
        <div class="ms-kpi" style="border-top: 3px solid {color};">
            <div class="ms-kpi-label">{html.escape(label)}</div>
            <div class="ms-kpi-value">{html.escape(str(value))}</div>
            <div class="ms-kpi-sub" style="color: {color};">{html.escape(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_risk_badge(level: str, color: str) -> str:
    return (
        f'<span class="ms-risk-pill" '
        f'style="color: {color}; border: 1px solid {color}66; background: {color}1f;">'
        f"{html.escape(level)} Risk</span>"
    )


def build_export_json() -> str:
    payload = {
        "database": "mentoring.db",
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "mentors": db.get_mentors(),
        "mentees": db.get_mentees(),
        "meetings": db.get_meetings(),
    }
    return json.dumps(payload, indent=2)


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

def render_dashboard() -> None:
    render_hero(
        "🎓 MentorSync AI",
        "Faculty Mentor–Mentee Meeting Tracker backed by SQLite (mentoring.db) with smart auto-assignment, note summarization, risk tagging, and live Copilot.",
    )

    stats = db.get_dashboard_stats()
    mentors = db.get_mentors()
    mentees = db.get_mentees()
    meetings = db.get_meetings()
    today_str = date.today().isoformat()

    if stats["total_mentors"] == 0 and stats["total_mentees"] == 0:
        st.info(
            "Your database (`mentoring.db`) is currently empty. Register mentors and mentees "
            "from the sidebar, or load demo data below to explore every feature immediately."
        )
        c1, c2 = st.columns([1, 4])
        with c1:
            if st.button("Load Sample Data", type="primary"):
                inserted = db.seed_sample_data()
                st.success(
                    f"Loaded {inserted['mentors']} mentors, {inserted['mentees']} mentees, "
                    f"and {inserted['meetings']} sample meetings."
                )
                st.rerun()
        with c2:
            if st.button("Register Manually →"):
                navigate_to("1. Register Mentors & Mentees")
        return

    due_today = sum(1 for m in meetings if m.get("follow_up_date") == today_str)
    at_risk_count = sum(
        1
        for m in meetings
        if ai.detect_risk_level(f"{m['discussion_points']} {m.get('action_items', '')}")["level"]
        != "Low"
    )
    coverage_pct = round((stats["assigned_mentees"] / max(1, stats["total_mentees"])) * 100)

    # AI Operational Brief
    brief_parts: list[str] = []
    if stats["unassigned_mentees"] > 0:
        brief_parts.append(
            f"<b>{stats['unassigned_mentees']} unassigned mentee(s)</b> can be auto-matched by branch &amp; load"
        )
    if due_today > 0:
        brief_parts.append(f"<b>{due_today} follow-up(s)</b> are due today")
    if at_risk_count > 0:
        brief_parts.append(
            f"<b>{at_risk_count} meeting note(s)</b> show academic risk signals"
        )
    brief_text = (
        " · ".join(brief_parts)
        if brief_parts
        else "All mentees are assigned and no urgent follow-ups are flagged today."
    )

    st.markdown(
        f"""
        <div class="ms-ai-banner">
            <div style="font-size:0.78rem;font-weight:700;color:#6366f1;margin-bottom:0.2rem;">
                ✦ AI Operational Brief
            </div>
            <div style="font-size:0.9rem;">{brief_text}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    b1, b2, b3, _ = st.columns([1.4, 1.3, 1.2, 3])
    if stats["unassigned_mentees"] > 0:
        with b1:
            if st.button("✦ Smart Auto-Assign", type="primary"):
                st.session_state["ai_suggestions"] = ai.suggest_mentor_assignments(
                    mentors, mentees
                )
                navigate_to("2. Assign Mentees")
    with b2:
        if st.button("✦ Ask AI Copilot"):
            navigate_to("4. AI Copilot & Live DB")
    with b3:
        if st.button("🗓️ Log Meeting"):
            navigate_to("3. Meetings & Follow-ups")

    st.write("")
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Total Mentors", stats["total_mentors"], "Active faculty", "#6366f1")
    with k2:
        render_kpi_card("Total Mentees", stats["total_mentees"], "Registered students", "#0ea5e9")
    with k3:
        render_kpi_card(
            "Assigned",
            stats["assigned_mentees"],
            f"{coverage_pct}% coverage",
            "#10b981",
        )
    with k4:
        render_kpi_card(
            "Unassigned",
            stats["unassigned_mentees"],
            "Action needed" if stats["unassigned_mentees"] else "All linked",
            "#f59e0b" if stats["unassigned_mentees"] else "#64748b",
        )
    with k5:
        render_kpi_card(
            "Meetings Logged",
            stats["total_meetings"],
            f"{due_today} due today",
            "#a855f7",
        )

    st.divider()
    left, right = st.columns([1.25, 1])

    with left:
        st.subheader("Mentor Workload & Allocation")
        max_load = max([1, *(int(m["mentee_count"]) for m in mentors)])
        for m in mentors:
            count = int(m["mentee_count"])
            ratio = min(1.0, max(0.0, count / max_load))
            st.markdown(
                f"**{m['name']}** — *{m['department']}*  \n"
                f"<span style='font-size:0.8rem;opacity:0.75;'>ID #{m['mentor_id']} · {count} mentee(s)</span>",
                unsafe_allow_html=True,
            )
            st.progress(ratio)

    with right:
        st.subheader("Assignment Coverage")
        st.metric("Mentees Mapped", f"{coverage_pct}%", f"{stats['assigned_mentees']} / {stats['total_mentees']}")
        st.progress(min(1.0, max(0.0, coverage_pct / 100.0)))
        st.caption(
            f"Risk-flagged meetings: **{at_risk_count}** · Follow-ups due today: **{due_today}**"
        )
        if stats["unassigned_mentees"] > 0:
            st.warning(
                f"{stats['unassigned_mentees']} mentee(s) are still unassigned. "
                "Use **2. Assign Mentees** for one-click AI matching."
            )
        else:
            st.success("100% of registered mentees are assigned to a mentor!")

    st.divider()
    st.subheader("Upcoming & Due Follow-ups")
    follow_ups = [
        m for m in meetings if m.get("follow_up_date") and m["follow_up_date"] >= today_str
    ]
    if follow_ups:
        follow_ups.sort(key=lambda x: x["follow_up_date"])
        cols = st.columns(min(3, len(follow_ups)))
        for idx, m in enumerate(follow_ups):
            risk = ai.detect_risk_level(f"{m['discussion_points']} {m.get('action_items', '')}")
            due_label = "Due Today" if m["follow_up_date"] == today_str else m["follow_up_date"]
            due_color = "#f59e0b" if m["follow_up_date"] == today_str else "#64748b"
            with cols[idx % len(cols)]:
                st.markdown(
                    f"""
                    <div class="ms-card">
                        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
                            <strong style="font-size:0.9rem;">{html.escape(m['mentee_name'])}</strong>
                            {render_risk_badge(risk['level'], risk['color'])}
                        </div>
                        <div style="font-size:0.78rem;opacity:0.75;margin:0.15rem 0 0.45rem 0;">
                            <code>{html.escape(m['usn'])}</code> · Mentor: {html.escape(m['mentor_name'] or 'Unassigned')}
                        </div>
                        <div style="font-size:0.84rem;margin-bottom:0.45rem;">
                            {html.escape(m['action_items'] or m['discussion_points'])}
                        </div>
                        <div style="font-size:0.75rem;font-weight:600;color:{due_color};">
                            Follow-up: {html.escape(due_label)}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
    else:
        st.info("No upcoming follow-up dates scheduled.")


def render_register_page() -> None:
    render_hero(
        "📝 Register Mentors & Mentees",
        "Feature 1: Add faculty mentors and student mentees to mentoring.db with live validation.",
        badge="Feature 1",
    )

    mentor_tab, mentee_tab = st.tabs(["Faculty Mentors", "Student Mentees"])

    with mentor_tab:
        form_col, list_col = st.columns([1, 1.35])
        with form_col:
            st.subheader("Add New Faculty Mentor")
            with st.form("register_mentor_form", clear_on_submit=True):
                mentor_name = st.text_input("Mentor Name *", placeholder="e.g., Dr. Kavitha Shetty")
                dept_choice = st.selectbox(
                    "Department *",
                    options=[*COMMON_DEPARTMENTS, "Other"],
                )
                custom_dept = st.text_input(
                    "Specify Department (if 'Other' selected)",
                    placeholder="e.g., Biotechnology",
                )
                submitted = st.form_submit_button("Register Mentor", type="primary")
                if submitted:
                    department = custom_dept.strip() if dept_choice == "Other" else dept_choice
                    try:
                        mentor_id = db.add_mentor(mentor_name, department)
                        st.success(
                            f"Mentor '{mentor_name.strip()}' registered successfully (ID #{mentor_id})."
                        )
                        st.rerun()
                    except ValueError as err:
                        st.error(str(err))

        with list_col:
            st.subheader("Registered Mentors")
            mentors = db.get_mentors()
            if mentors:
                for m in mentors:
                    st.markdown(
                        f"""
                        <div class="ms-card" style="display:flex;justify-content:space-between;align-items:center;">
                            <div>
                                <div style="font-weight:600;font-size:0.95rem;">{html.escape(m['name'])}</div>
                                <div style="font-size:0.8rem;opacity:0.75;">
                                    {html.escape(m['department'])} · ID #{m['mentor_id']}
                                </div>
                            </div>
                            <div style="font-weight:600;font-size:0.82rem;color:#6366f1;">
                                {m['mentee_count']} mentee(s)
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                with st.expander("Remove a mentor"):
                    mentor_to_delete = st.selectbox(
                        "Select mentor to delete",
                        options=mentors,
                        format_func=format_mentor_label,
                        key="delete_mentor_select",
                    )
                    st.caption("Deleting a mentor leaves their assigned mentees unassigned.")
                    if st.button("Delete Selected Mentor", key="delete_mentor_btn"):
                        db.delete_mentor(mentor_to_delete["mentor_id"])
                        st.session_state.pop("ai_suggestions", None)
                        st.success(f"Deleted mentor '{mentor_to_delete['name']}'.")
                        st.rerun()
            else:
                st.info("No mentors registered yet. Use the form on the left to add one.")

    with mentee_tab:
        st.subheader("Add New Student Mentee")
        mentors = db.get_mentors()
        mentor_options: list[dict | None] = [None, *mentors]

        with st.form("register_mentee_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                usn = st.text_input(
                    "USN (Unique Student Number) *", placeholder="e.g., 1MS23CS045"
                )
                semester = st.number_input("Semester *", min_value=1, max_value=8, value=1, step=1)
            with c2:
                mentee_name = st.text_input("Mentee Name *", placeholder="e.g., Meera Iyer")
                selected_mentor = st.selectbox(
                    "Assign Mentor (Optional)",
                    options=mentor_options,
                    format_func=lambda m: "Leave Unassigned (assign later)"
                    if m is None
                    else format_mentor_label(m),
                )
            submitted = st.form_submit_button("Register Mentee", type="primary")
            if submitted:
                mentor_id = selected_mentor["mentor_id"] if selected_mentor else None
                try:
                    mentee_id = db.add_mentee(
                        usn=usn,
                        name=mentee_name,
                        semester=int(semester),
                        mentor_id=mentor_id,
                    )
                    st.success(
                        f"Mentee '{mentee_name.strip()}' ({usn.strip().upper()}) "
                        f"registered successfully (ID #{mentee_id})."
                    )
                except ValueError as err:
                    st.error(str(err))

        st.divider()
        st.subheader("Registered Mentees")
        search_text = st.text_input(
            "Filter by name or USN",
            placeholder="Type to search mentees...",
            key="mentee_search",
        ).strip().lower()
        mentees = db.get_mentees()
        if search_text:
            mentees = [
                s
                for s in mentees
                if search_text in s["name"].lower() or search_text in s["usn"].lower()
            ]

        if mentees:
            mentee_df = pd.DataFrame(
                [
                    {
                        "Mentee ID": s["mentee_id"],
                        "USN": s["usn"],
                        "Name": s["name"],
                        "Semester": s["semester"],
                        "Assigned Mentor": s["mentor_name"] or "Unassigned",
                        "Department": s["mentor_department"] or "—",
                    }
                    for s in mentees
                ]
            )
            st.dataframe(mentee_df, hide_index=True, width="stretch")

            with st.expander("Remove a mentee"):
                mentee_to_delete = st.selectbox(
                    "Select mentee to delete",
                    options=mentees,
                    format_func=format_mentee_label,
                    key="delete_mentee_select",
                )
                st.caption("Deleting a mentee also removes their meeting history.")
                if st.button("Delete Selected Mentee", key="delete_mentee_btn"):
                    db.delete_mentee(mentee_to_delete["mentee_id"])
                    st.session_state.pop("ai_suggestions", None)
                    st.success(f"Deleted mentee '{mentee_to_delete['name']}'.")
                    st.rerun()
        else:
            st.info("No matching mentees found.")


def render_assign_page() -> None:
    render_hero(
        "🔗 Assign Mentees to Mentor",
        "Feature 2: Use the AI Smart Mentor Matcher for branch/load balancing, or manually assign, reassign, and unassign mentees.",
        badge="Feature 2",
    )

    mentors = db.get_mentors()
    all_mentees = db.get_mentees()

    if not mentors:
        st.warning("Register at least one mentor first in **1. Register Mentors & Mentees**.")
        return
    if not all_mentees:
        st.warning("Register at least one mentee first in **1. Register Mentors & Mentees**.")
        return

    unassigned_count = sum(1 for s in all_mentees if s["mentor_id"] is None)

    # AI Smart Mentor Matcher
    st.markdown(
        """
        <div class="ms-ai-banner">
            <div style="font-size:0.82rem;font-weight:700;color:#6366f1;margin-bottom:0.2rem;">
                ✦ AI Smart Mentor Matcher
            </div>
            <div style="font-size:0.86rem;">
                Matches unassigned mentees to mentors by USN branch code (<code>CS</code>, <code>IS</code>, <code>EC</code>, etc.) and lowest current workload.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    ai_col1, ai_col2, _ = st.columns([1.6, 1.4, 3])
    with ai_col1:
        if st.button(
            f"✦ Generate AI Suggestions ({unassigned_count})"
            if unassigned_count
            else "All Mentees Assigned",
            type="primary",
            disabled=unassigned_count == 0,
        ):
            st.session_state["ai_suggestions"] = ai.suggest_mentor_assignments(
                mentors, all_mentees
            )
            st.rerun()

    suggestions = st.session_state.get("ai_suggestions", [])
    # Drop stale suggestions whose mentees are already assigned
    unassigned_ids = {int(s["mentee_id"]) for s in all_mentees if s["mentor_id"] is None}
    valid_mentor_ids = {int(m["mentor_id"]) for m in mentors}
    suggestions = [
        sg
        for sg in suggestions
        if int(sg["mentee_id"]) in unassigned_ids and int(sg["mentor_id"]) in valid_mentor_ids
    ]
    st.session_state["ai_suggestions"] = suggestions

    if suggestions:
        for sg in suggestions:
            st.markdown(
                f"""
                <div class="ms-card" style="display:flex;justify-content:space-between;align-items:center;gap:0.75rem;">
                    <div>
                        <strong>{html.escape(sg['mentee_name'])}</strong>
                        <code>{html.escape(sg['usn'])}</code>
                        <span style="color:#6366f1;font-weight:700;margin:0 0.35rem;">→</span>
                        <strong>{html.escape(sg['mentor_name'])}</strong>
                        <div style="font-size:0.78rem;opacity:0.78;margin-top:0.15rem;">
                            {html.escape(sg['reason'])}
                        </div>
                    </div>
                    <span class="ms-risk-pill" style="color:#10b981;border:1px solid #10b98166;background:#10b9811f;">
                        {sg['confidence']}% match
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        ac1, ac2, _ = st.columns([1.8, 1, 3])
        with ac1:
            if st.button(f"Apply All {len(suggestions)} AI Assignments", type="primary"):
                for sg in suggestions:
                    db.assign_mentees_to_mentor(sg["mentor_id"], [sg["mentee_id"]])
                st.session_state["ai_suggestions"] = []
                st.success(f"Applied {len(suggestions)} AI mentor assignment(s) to mentoring.db!")
                st.rerun()
        with ac2:
            if st.button("Dismiss"):
                st.session_state["ai_suggestions"] = []
                st.rerun()

    st.divider()
    selected_mentor = st.selectbox(
        "Manual Target Mentor",
        options=mentors,
        format_func=format_mentor_label,
    )
    target_mentor_id = selected_mentor["mentor_id"]

    show_only_unassigned = st.checkbox(
        "Show only unassigned mentees",
        value=True,
        help="Uncheck to also reassign mentees who are currently linked to another mentor.",
    )

    candidate_mentees = [
        s
        for s in all_mentees
        if (s["mentor_id"] is None if show_only_unassigned else s["mentor_id"] != target_mentor_id)
    ]

    st.subheader(f"Manual Assignment to {selected_mentor['name']}")
    if candidate_mentees:
        with st.form("assign_mentees_form"):
            chosen_mentees = st.multiselect(
                "Select one or more mentees",
                options=candidate_mentees,
                format_func=format_mentee_label,
                placeholder="Choose mentees to assign...",
            )
            assign_btn = st.form_submit_button("Assign Selected Mentees", type="primary")
            if assign_btn:
                try:
                    count = db.assign_mentees_to_mentor(
                        mentor_id=target_mentor_id,
                        mentee_ids=[s["mentee_id"] for s in chosen_mentees],
                    )
                    st.session_state["ai_suggestions"] = []
                    st.success(f"Assigned {count} mentee(s) to {selected_mentor['name']}.")
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))
    else:
        st.info(
            "No unassigned mentees available right now. Uncheck the filter above to reassign mentees."
            if show_only_unassigned
            else f"All registered mentees are already assigned to {selected_mentor['name']}."
        )

    st.divider()
    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader(f"Currently Assigned to {selected_mentor['name']}")
        assigned = db.get_mentees(mentor_id=target_mentor_id)
        if assigned:
            for s in assigned:
                rc1, rc2 = st.columns([4, 1.1])
                rc1.markdown(
                    f"**{s['name']}** — `{s['usn']}` (Sem {s['semester']})"
                )
                if rc2.button("Unassign", key=f"unassign_{s['mentee_id']}"):
                    db.unassign_mentee(s["mentee_id"])
                    st.rerun()
        else:
            st.info("No mentees currently assigned to this mentor.")

    with col_right:
        st.subheader("All Mentor–Mentee Mappings")
        mapping_df = pd.DataFrame(
            [
                {
                    "USN": s["usn"],
                    "Mentee": s["name"],
                    "Sem": s["semester"],
                    "Mentor": s["mentor_name"] or "Unassigned",
                    "Department": s["mentor_department"] or "—",
                }
                for s in all_mentees
            ]
        )
        st.dataframe(mapping_df, hide_index=True, width="stretch")


def render_meetings_page() -> None:
    render_hero(
        "🗓️ Meetings & Follow-ups",
        "Record periodic discussions, or paste messy notes into the AI Note Assistant to extract summaries, action items, risk tags, and follow-up dates.",
        badge="AI Notes",
    )

    mentees = db.get_mentees()
    if not mentees:
        st.warning("Register at least one mentee before recording meetings.")
        return

    st.session_state.setdefault("meeting_raw_note", "")
    st.session_state.setdefault("meeting_summary_draft", "")
    st.session_state.setdefault("meeting_actions_draft", "")
    st.session_state.setdefault("meeting_followup_draft", None)
    st.session_state.setdefault("meeting_risk_draft", None)

    ai_col, form_col = st.columns([1, 1.35])

    with ai_col:
        st.markdown(
            """
            <div class="ms-ai-banner">
                <div style="font-size:0.82rem;font-weight:700;color:#6366f1;margin-bottom:0.2rem;">
                    ✦ AI Meeting Note Assistant
                </div>
                <div style="font-size:0.82rem;">
                    Paste raw notes to auto-extract summary, action items, risk level, and follow-up date.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Try Messy Note Example"):
            st.session_state["meeting_raw_note"] = ai.MESSY_NOTE_SAMPLE
            st.rerun()

        raw_note = st.text_area(
            "Raw meeting notes",
            key="meeting_raw_note",
            height=145,
            placeholder="Paste unstructured notes from your mentoring meeting...",
        )
        if st.button("✦ Extract Summary, Actions & Risk", type="primary"):
            try:
                result = ai.summarize_meeting_note(raw_note)
                st.session_state["meeting_summary_draft"] = result["summary"]
                st.session_state["meeting_actions_draft"] = result["action_items"]
                st.session_state["meeting_followup_draft"] = result["follow_up_date"]
                st.session_state["meeting_risk_draft"] = result
                st.success(f"Extracted summary & detected {result['risk_level']} Risk!")
                st.rerun()
            except ValueError as err:
                st.warning(str(err))

        risk_info = st.session_state.get("meeting_risk_draft")
        if risk_info:
            st.markdown(
                f"Detected Risk: {render_risk_badge(risk_info['risk_level'], risk_info['risk_color'])} "
                f"<span style='font-size:0.78rem;opacity:0.75;'>"
                f"({', '.join(html.escape(k) for k in risk_info['risk_hits'])})</span>",
                unsafe_allow_html=True,
            )

    with form_col:
        st.subheader("Save Meeting Record")
        with st.form("record_meeting_form"):
            c1, c2, c3 = st.columns([2, 1, 1])
            with c1:
                selected_mentee = st.selectbox(
                    "Mentee *",
                    options=mentees,
                    format_func=format_mentee_label,
                )
            with c2:
                meeting_date = st.date_input("Meeting Date *", value=date.today())
            with c3:
                follow_up_date = st.date_input(
                    "Follow-up Date",
                    value=st.session_state.get("meeting_followup_draft"),
                )

            discussion_points = st.text_area(
                "Discussion Points / Concerns *",
                value=st.session_state.get("meeting_summary_draft", ""),
                height=95,
                placeholder="Summarize academic progress, attendance, concerns raised, etc.",
            )
            action_items = st.text_area(
                "Action Items",
                value=st.session_state.get("meeting_actions_draft", ""),
                height=95,
                placeholder="List next steps agreed upon with the mentee.",
            )
            save_btn = st.form_submit_button("Save Meeting Record", type="primary")
            if save_btn:
                try:
                    meeting_id = db.add_meeting(
                        mentee_id=selected_mentee["mentee_id"],
                        meeting_date=meeting_date.isoformat(),
                        discussion_points=discussion_points,
                        action_items=action_items,
                        follow_up_date=follow_up_date.isoformat() if follow_up_date else None,
                    )
                    st.session_state["meeting_summary_draft"] = ""
                    st.session_state["meeting_actions_draft"] = ""
                    st.session_state["meeting_followup_draft"] = None
                    st.session_state["meeting_risk_draft"] = None
                    st.session_state["meeting_raw_note"] = ""
                    st.success(f"Meeting record saved successfully (ID #{meeting_id}).")
                    st.rerun()
                except ValueError as err:
                    st.error(str(err))

    st.divider()
    st.subheader("Meeting History")
    mentors = db.get_mentors()
    fc1, fc2 = st.columns(2)
    with fc1:
        filter_mentor = st.selectbox(
            "Filter by Mentor",
            options=[None, *mentors],
            format_func=lambda m: "All Mentors" if m is None else format_mentor_label(m),
        )
    with fc2:
        filter_mentee = st.selectbox(
            "Filter by Mentee",
            options=[None, *mentees],
            format_func=lambda s: "All Mentees" if s is None else f"{s['name']} ({s['usn']})",
        )

    meetings = db.get_meetings(
        mentor_id=filter_mentor["mentor_id"] if filter_mentor else None,
        mentee_id=filter_mentee["mentee_id"] if filter_mentee else None,
    )

    if meetings:
        for m in meetings:
            risk = ai.detect_risk_level(f"{m['discussion_points']} {m.get('action_items', '')}")
            fu_html = (
                f" · Follow-up: <code>{html.escape(m['follow_up_date'])}</code>"
                if m.get("follow_up_date")
                else ""
            )
            st.markdown(
                f"""
                <div class="ms-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                        <div>
                            <strong>{html.escape(m['mentee_name'])}</strong>
                            <code>{html.escape(m['usn'])}</code>
                            <span style="font-size:0.8rem;opacity:0.75;">
                                · Mentor: {html.escape(m['mentor_name'] or 'Unassigned')}
                                · Met <code>{html.escape(m['meeting_date'])}</code>{fu_html}
                            </span>
                        </div>
                        {render_risk_badge(risk['level'], risk['color'])}
                    </div>
                    <div style="margin-top:0.5rem;font-size:0.88rem;">
                        <b>Discussion:</b> {html.escape(m['discussion_points'])}
                    </div>
                    <div style="margin-top:0.25rem;font-size:0.85rem;opacity:0.9;white-space:pre-line;">
                        <b>Action Items:</b> {html.escape(m['action_items'] or '—')}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with st.expander("Delete a meeting record"):
            meeting_to_delete = st.selectbox(
                "Select meeting to delete",
                options=meetings,
                format_func=lambda m: (
                    f"#{m['meeting_id']} | {m['meeting_date']} — {m['mentee_name']} ({m['usn']})"
                ),
            )
            if st.button("Delete Selected Meeting"):
                db.delete_meeting(meeting_to_delete["meeting_id"])
                st.success(f"Deleted meeting #{meeting_to_delete['meeting_id']}.")
                st.rerun()
    else:
        st.info("No meeting records match the selected filters.")


def render_copilot_and_db_page() -> None:
    render_hero(
        "✦ AI Copilot & Live DB Inspector",
        "Ask natural-language questions over live mentoring.db records, inspect exact SQLite tables, or export a JSON snapshot.",
        badge="Live DB",
    )

    mentors = db.get_mentors()
    mentees = db.get_mentees()
    meetings = db.get_meetings()

    copilot_tab, db_tab = st.tabs(["✦ AI Mentor Copilot", "Live SQLite Tables"])

    with copilot_tab:
        st.session_state.setdefault(
            "copilot_messages",
            [
                {
                    "role": "assistant",
                    "content": (
                        "Hi! I'm your **MentorSync AI Copilot** (on-device Q&A over live `mentoring.db` data). "
                        "Click a quick prompt below or type your own question!"
                    ),
                }
            ],
        )

        qc1, qc2, qc3, qc4 = st.columns(4)
        quick_prompt: str | None = None
        if qc1.button("Due today?"):
            quick_prompt = "Who needs follow-up today?"
        if qc2.button("Unassigned list"):
            quick_prompt = "Which mentees are unassigned?"
        if qc3.button("Workload balance"):
            quick_prompt = "Analyze mentor workload balance"
        if qc4.button("At-risk students"):
            quick_prompt = "Flag at-risk students"

        typed_prompt = st.chat_input(
            "Ask about follow-ups, unassigned mentees, workload, or draft a check-in message..."
        )
        prompt = typed_prompt or quick_prompt
        if prompt:
            st.session_state["copilot_messages"].append({"role": "user", "content": prompt})
            reply = ai.answer_copilot_query(prompt, mentors, mentees, meetings)
            st.session_state["copilot_messages"].append({"role": "assistant", "content": reply})

        for msg in st.session_state["copilot_messages"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    with db_tab:
        st.download_button(
            label="Download JSON Snapshot (mentoring_snapshot.json)",
            data=build_export_json(),
            file_name="mentoring_snapshot.json",
            mime="application/json",
            type="primary",
        )
        st.markdown(
            "**Schema Chain:** `mentors (mentor_id)` ──▶ `mentees (mentor_id, mentee_id)` ──▶ `meetings (mentee_id, meeting_id)`"
        )

        st.subheader(f"Table: `mentors` ({len(mentors)} rows)")
        if mentors:
            st.dataframe(
                pd.DataFrame(mentors)[["mentor_id", "name", "department"]],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("0 rows")

        st.subheader(f"Table: `mentees` ({len(mentees)} rows)")
        if mentees:
            st.dataframe(
                pd.DataFrame(mentees)[["mentee_id", "mentor_id", "usn", "name", "semester"]],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("0 rows")

        st.subheader(f"Table: `meetings` ({len(meetings)} rows)")
        if meetings:
            st.dataframe(
                pd.DataFrame(meetings)[
                    [
                        "meeting_id",
                        "mentee_id",
                        "meeting_date",
                        "discussion_points",
                        "action_items",
                        "follow_up_date",
                    ]
                ],
                hide_index=True,
                width="stretch",
            )
        else:
            st.caption("0 rows")


def main() -> None:
    inject_styles()

    # Safely apply programmatic navigation before instantiating the sidebar radio.
    pending_nav = st.session_state.pop("pending_nav", None)
    if pending_nav in NAV_OPTIONS:
        st.session_state["nav_radio"] = pending_nav

    st.sidebar.markdown("## 🎓 MentorSync AI")
    st.sidebar.caption("Mentor–Mentee Meeting Tracker")

    page = st.sidebar.radio(
        "Navigation",
        options=NAV_OPTIONS,
        key="nav_radio",
        label_visibility="collapsed",
    )

    st.sidebar.divider()
    stats = db.get_dashboard_stats()
    st.sidebar.caption(
        f"**Database:** `mentoring.db`\n\n"
        f"Mentors: **{stats['total_mentors']}** | "
        f"Mentees: **{stats['total_mentees']}**\n\n"
        f"Unassigned: **{stats['unassigned_mentees']}** | "
        f"Meetings: **{stats['total_meetings']}**"
    )
    st.sidebar.caption("AI features run locally with deterministic heuristics (no API key needed).")

    if page == "Dashboard":
        render_dashboard()
    elif page == "1. Register Mentors & Mentees":
        render_register_page()
    elif page == "2. Assign Mentees":
        render_assign_page()
    elif page == "3. Meetings & Follow-ups":
        render_meetings_page()
    elif page == "4. AI Copilot & Live DB":
        render_copilot_and_db_page()


if __name__ == "__main__":
    main()
