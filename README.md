# MentorSync AI — Mentor - Mentee Meeting Tracker

An AI-assisted software engineering assessment project built with **Python**, **Streamlit**, and **SQLite** (`mentoring.db`), enhanced with polished UI styling and on-device AI helpers (no external API keys required).

## Features

- **Dashboard:** Gradient hero header, live **AI Operational Brief**, KPI cards, mentor workload progress bars, assignment coverage meter, risk-tagged upcoming follow-ups, and one-click sample data loading.
- **Feature 1 — Register Mentors & Mentees:**
  - Add faculty mentors (`name`, `department`) with duplicate validation and directory cards.
  - Add student mentees (`usn`, `name`, `semester`, optional mentor assignment) with uppercase USN normalization, unique USN validation, semester range check (`1–8`), and live search.
- **Feature 2 — Assign Mentees to Mentor:**
  - **✦ AI Smart Mentor Matcher:** Automatically pairs unassigned mentees by USN branch code (`CS`, `IS`, `EC`, `EE`, `ME`, `CV`, `AI`, `DS`) and lowest mentor workload, showing match confidence before applying.
  - Manual multi-select assignment, reassignment toggle, one-click unassign buttons, and live mapping table.
- **Meetings & Follow-ups:**
  - **✦ AI Meeting Note Assistant:** Paste messy meeting notes (or click **Try Messy Note Example**) to auto-extract a summary, bulleted action items, a `Low`/`Medium`/`High` risk tag, and a recommended follow-up date.
  - Filterable meeting history cards with risk badges and safe deletion.
- **AI Copilot & Live DB Inspector:**
  - Chat with **MentorSync AI Copilot** over live `mentoring.db` records (*Due today?*, *Unassigned list*, *Workload balance*, *At-risk students*, or draft check-in messages).
  - Inspect exact `mentors`, `mentees`, and `meetings` table rows and download a JSON snapshot.

## Database Schema (`mentoring.db`)

| Table | Columns |
| --- | --- |
| `mentors` | `mentor_id` (PK), `name`, `department` |
| `mentees` | `mentee_id` (PK), `mentor_id` (FK → `mentors.mentor_id`), `usn` (UNIQUE), `name`, `semester` |
| `meetings` | `meeting_id` (PK), `mentee_id` (FK → `mentees.mentee_id`), `meeting_date`, `discussion_points`, `action_items`, `follow_up_date` |

## Project Structure

```text
mentor-mentee-tracker/
├── .streamlit/
│   └── config.toml         # Custom Streamlit theme palette
├── app.py                  # MentorSync AI Streamlit web application
├── ai_helpers.py           # On-device AI matching, note summary, risk & Q&A helpers
├── database.py             # SQLite schema & CRUD layer (creates mentoring.db)
├── requirements.txt        # Python dependencies
├── .gitignore              # Git ignore rules (.venv, cache, local DB)
├── tests/
│   ├── test_database.py    # Unit tests for schema & CRUD features
│   └── test_ai_helpers.py  # Unit tests for AI matching, summary & Copilot helpers
└── README.md               # Setup, usage, and Git/GitHub guide
```

## Setup & Run (Windows PowerShell)

```powershell
cd C:\Users\akash\.gemini\antigravity\scratch\mentor-mentee-tracker
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## Running Unit Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
