# SKIT-DS-2023-2027-029
Final Year Project - TIM (Task Interdependency Mapper) : Student Mental Health Support System


## SOR scoring

The dependency-graph endpoint computes a live Structural Overload Relief (SOR) score
for every task and returns the score and its components on each graph node:

`SOR(v) = S(v) + O(v) + R(v) + D(v) - P(v)`

The score uses three task inputs and two dependency-derived factors:

- `S(v)`: structural impact. The required importance labels `High`, `Med`, and
  `Low` map to 3, 2, and 1.
- `O(v)`: overload association, calculated as the number of unique, incomplete
  prerequisite tasks in the task's dependency chain. The dependency graph is
  traversed prerequisite-first; a completed task and its prerequisite chain no
  longer contribute to downstream overload.
- `R(v)`: prerequisite priority, calculated as the number of incomplete tasks
  that depend on this task through an unresolved prerequisite chain. This raises
  the score of tasks that unblock other work.
- `D(v)`: deadline pressure, 5 when due/overdue, and otherwise
  `5 / (1 + days remaining)`, capped at 5.
- `P(v)`: mood-based feasibility relief subtracted from the score. Mood labels map
  to `high energy=1`, `good=2`, `neutral=3`, `fatigued=4`, and `overwhelmed=5`.
  Structural impact, overload, deadline, and mood are all required; missing or
  unsupported values and cyclic dependency graphs are reported as API validation
  errors.

The dashboard displays the score and factor breakdown and orders its task list from
highest to lowest SOR score. Scores are computed from current task status and graph
data when the graph is requested; they are not persisted to `tasks.sor_score`.
Task records must include importance, deadline, and mood. Existing SQLite databases
using numeric importance values need to be recreated or migrated to the categorical
`High`/`Med`/`Low` values before use.

Task recommendations also account for available user capacity. The recommendation
endpoint accepts `available_capacity` (or `capacity`) on a 1-5 scale. If omitted,
TIM uses the student's latest journal energy rating and defaults to 3. Task effort
is estimated from task priority (1-5), falling back to importance. Tasks that fit
the remaining capacity are ranked ahead of over-capacity work, then sorted by SOR
score and task ID. Each recommendation reports `estimated_effort`, `capacity_fit`,
and `available_capacity`.

## Recommendation interface milestone

The React frontend provides an initial recommendation screen for student `1`. It
loads `/students/1/dependency-graph`, shows the highest-scoring task whose
prerequisites are complete, and lists the other ready tasks in descending SOR score.
Incomplete tasks with unfinished prerequisites are counted as waiting, not presented
as actionable recommendations. If the frontend and API are on different origins,
set `VITE_API_BASE_URL` to the backend origin before starting/building the frontend.

## Prerequisites

When adding or editing a task, link existing tasks that must be completed first,
or mark the task as a prerequisite for existing work. Prerequisite links appear
in the dependency graph; tasks that unblock unfinished work are highlighted and
receive a higher SOR score. A task cannot be marked done until its prerequisites
are complete, and dependency cycles are rejected.



# TIM — Task & Intent Management (Frontend)

TIM is a task and dependency management web application designed to help users organize workloads, map task interdependencies, and track daily mood and energy levels in a single workspace.

---

## Frontend Progress & Implemented Features

### 1. Core Workspace & Navigation
- **Streamlined Navigation Architecture:** Designed a persistent sidebar layout for core views (**Dashboard**, **Journal**, **Settings**) alongside a dedicated **Profile** card in the account footer to eliminate duplicate navigation clutter.
- **Topbar Controls:** Implemented real-time task search filtering across titles, subjects, and task types, paired with quick-access notification and settings icon controls in the top-right header.
- **Responsive Layout:** Built adaptive CSS Grid and Flexbox layouts supporting desktop, tablet, and mobile viewports.

### 2. Task Management & Custom Dependencies
- **Full CRUD Task Workflow:** Users can create, edit, delete, inspect, and update task statuses (`Backlog`, `Pending`, `In Progress`, `Done`) directly from the dashboard table or task detail modal.
- **Optional Task Dependency Builder:** Added an expandable dependency section inside the Add/Edit Task modal allowing users to:
  - Link prerequisite tasks from their existing task list (`dependsOn`).
  - Define custom dependency relationships or blocker notes (`dependencyNote`).
  - View linked prerequisites and dependency notes inside the Task Detail inspection modal.

### 3. Interactive Dependency Graph & Snapshots
- **Dashboard Graph Preview:** Displays an interactive visual preview of connected tasks with status indicators and SVG dependency lines.
- **Full Graph View:** Activated directly from the dashboard's **"View full graph"** button, providing an expanded canvas with status legends, node inspection, and print/export support.
- **Historical Graph Snapshots:** Users can save point-in-time snapshots of their task dependency graph from the **Profile** screen and view them in a read-only **Snapshot Viewer**.

### 4. Daily Check-Ins, Mood Logging & Journal
- **Dashboard Quick Mood Logger:** Allows users to log their current mental/energy state (`Focused / Good`, `High Energy`, `Neutral`, `Fatigued`, `Overwhelmed`) with timestamped reflection notes.
- **Dedicated Journal & Reflection View:** Features a 1–5 rating tracker for **Mood**, **Stress**, and **Energy**, guided reflection prompts, and an editable diary entry.
- **Profile-Linked Journal Persistence:** Journal entries and check-in ratings are saved to the backend under the configured student profile and loaded as a user-scoped entry history.
- **Reflection Insights:** Shows recent mood, stress, and energy averages with supportive, non-clinical observations based on the latest seven entries.

### 5. User Profile, Settings & Local Persistence
- **Account & Preferences Management:** Users can update profile details (name, email, workspace handle), toggle notification/reminder preferences, and manage active sessions.
- **Client-Side State Persistence:** Integrated `localStorage` synchronization for tasks, dashboard mood logs, graph snapshots, and authentication state so data persists across page reloads during prototyping. New journal entries are stored through the user-scoped backend API; older device-only entries remain visible but are not included in profile insights.
- **Prototype Authentication UI:** Built a split-screen Sign In / Sign Up flow ready for backend authentication integration.

The journal API is available at `GET` and `POST /students/{student_id}/journal-entries`. The current prototype uses student profile `1` for the journal and recommendation screens; that profile must exist in the database. The prototype authentication flow is not connected to backend authentication yet. Existing SQLite databases are upgraded on startup to add the optional journal-entry title column.

---

## Tech Stack
- **Framework:** React (Hooks: `useState`, `useMemo`)
- **Icons:** `lucide-react`
- **Styling:** Custom CSS (`DM Sans` & `Space Grotesk` typography, CSS variables, responsive grid/flexbox)
- **Storage:** Browser `localStorage` (Prototype persistence layer)

---

## Project Structure
```text
├── index.html          # Entry HTML document
└── src/
    ├── main.jsx        # React DOM root mount
    ├── App.jsx         # Core application views, modals, state & routing
    └── styles.css      # Complete styling, themes, and responsive rules