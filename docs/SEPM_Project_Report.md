# Software Engineering & Project Management (SEPM) Project Report

**Project Title:** CampusFix — Campus Issue & Maintenance Ticketing System  
**Course:** Software Engineering and Project Management (5th Semester)  
**Team Size:** 3–4 Members  
**Technology Stack:** Python 3.14, Flask 3.1, SQLite3, HTML5/CSS3, Pytest  

---

## 1. Project Proposal

### 1.1 Problem Statement
In most college campuses, maintenance issues (broken projectors, Wi-Fi outages, electrical faults, plumbing leaks) are reported informally via phone calls, paper registers, or WhatsApp messages. This leads to lost requests, no visibility into repair progress, unclear technician accountability, and zero historical data for recurring faults.

### 1.2 Objectives
1. Provide a centralized web portal for students and faculty to report campus maintenance issues with location, category, and priority.
2. Enable Maintenance Coordinators (Admins) to triage, assign technicians, set target due dates, and monitor overdue tickets.
3. Allow Technicians to view their work queue, update repair progress, and record resolution notes.
4. Maintain an immutable audit trail (`ticket_logs`) and collect reporter confirmation/ratings upon closure.

### 1.3 Scope
* **In Scope:** Role-based authentication (Student, Admin, Technician), ticket creation, assignment, status lifecycle management, dashboard filtering/search, audit logging, and user management.
* **Out of Scope:** Native mobile apps, automated SMS/email gateways, inventory/spare-parts billing.

### 1.4 Team Role Allocation (4-Member Team)
| Member | Primary Role | Responsibilities |
| :--- | :--- | :--- |
| Member 1 | Project Manager & Backend Lead | Sprint planning, Flask routes (`app.py`), RBAC, COCOMO & Risk Matrix |
| Member 2 | Database & QA Lead | SQLite schema (`db.py`), seed data, Pytest suite (`tests/test_app.py`) |
| Member 3 | Frontend Developer | Jinja2 templates (`templates/`), responsive CSS (`static/style.css`) |
| Member 4 | Systems Analyst & Documentation | SRS, UML/Mermaid diagrams, WBS, Gantt chart, final report |

---

## 2. Software Requirements Specification (SRS)

### 2.1 User Classes & Characteristics
1. **Student / Reporter:** Submits issues, tracks personal tickets, adds comments, confirms resolution (closes or reopens tickets).
2. **Admin (Maintenance Coordinator):** Views all campus tickets, filters by status/priority/category, assigns technicians with due dates, manages staff accounts.
3. **Technician:** Views assigned tickets, transitions work from `Assigned` → `In Progress` → `Resolved`, records resolution notes.

### 2.2 Functional Requirements
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-01** | User Authentication | Users shall sign in with email and hashed password (`werkzeug.security`). |
| **FR-02** | Student Registration | New students shall self-register with unique campus email and department. |
| **FR-03** | Role-Based Access Control | Routes shall enforce role permissions (`student`, `admin`, `technician`), returning HTTP 403 for unauthorized actions. |
| **FR-04** | Ticket Submission | Reporters shall create tickets with title, category, location, priority (`Low`, `Medium`, `High`), and description. Auto-generates code `CMP-XXXX`. |
| **FR-05** | Dashboard & Filtering | Users shall view role-scoped summary KPIs (Total, Open/Assigned, In Progress, Resolved/Closed, Overdue) and filter by status, priority, category, or keyword. |
| **FR-06** | Technician Assignment | Admins shall assign an active technician and optional target due date, transitioning `Open` tickets to `Assigned`. |
| **FR-07** | Lifecycle Transitions | System shall enforce valid state transitions per role (`Assigned` → `In Progress` → `Resolved` → `Closed` / `Open`). |
| **FR-08** | Resolution & Rating | Reporters shall confirm `Resolved` tickets as `Closed` (with 1–5★ rating) or reopen them to `Open`. |
| **FR-09** | Audit Trail & Comments | Every creation, assignment, status change, and comment shall be logged in `ticket_logs` with actor and timestamp. |
| **FR-10** | User Management | Admins shall view all users and create new Technician, Admin, or Student accounts. |

### 2.3 Non-Functional Requirements
* **NFR-01 (Security):** Passwords stored using salted cryptographic hashes (`scrypt`/`pbkdf2`); parameterized SQL queries prevent SQL injection.
* **NFR-02 (Usability):** Clean, responsive UI requiring zero external CSS/JS CDNs (works offline on campus intranet).
* **NFR-03 (Performance):** Local page loads and SQLite queries complete under 200 ms for up to 10,000 tickets.
* **NFR-04 (Maintainability):** Modular Flask application factory (`create_app`) with separated database layer (`db.py`) and automated test suite.
* **NFR-05 (Reliability):** Foreign key constraints (`PRAGMA foreign_keys = ON`) and `CHECK` constraints ensure data integrity.

---

## 3. Project Management Plan

### 3.1 SDLC Methodology: Agile Scrum
The project follows **Agile Scrum** across **3 Sprints (2 weeks each = 6 weeks total)**:
* **Sprint 1 (Weeks 1–2):** Requirements gathering, SRS, ER design, SQLite schema (`db.py`), authentication & registration.
* **Sprint 2 (Weeks 3–4):** Ticket submission, Admin assignment workflow, Technician status updates, audit log.
* **Sprint 3 (Weeks 5–6):** Dashboard KPIs & filters, user management, automated testing (`pytest`), documentation & demo prep.

### 3.2 Work Breakdown Structure (WBS)
1. **1.0 Initiation & Planning** — Proposal, Scope, WBS, Gantt Chart, Risk Register
2. **2.0 Analysis & Design** — SRS, Use Case, ER, Sequence & Statechart Diagrams
3. **3.0 Implementation**
   * 3.1 Database Layer (`db.py`) & Seed Data
   * 3.2 Backend Routes & RBAC (`app.py`)
   * 3.3 Frontend Templates & Styling (`templates/`, `static/style.css`)
4. **4.0 Quality Assurance** — Test Plan, Pytest Suite (`tests/test_app.py`), Bug Fixes
5. **5.0 Deployment & Handover** — README, Final SEPM Report, Viva Demo

### 3.3 Project Timeline (Gantt Chart)
| Task | W1 | W2 | W3 | W4 | W5 | W6 |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| Proposal, SRS & UML Design | █ | █ | | | | |
| DB Schema & Auth (Sprint 1) | | █ | | | | |
| Ticket CRUD & Assignment (Sprint 2) | | | █ | █ | | |
| Dashboard, Filters & Admin UI (Sprint 3) | | | | | █ | |
| Automated Testing & Bug Fixing | | | | | █ | █ |
| Final Report & Viva Demo | | | | | | █ |

```mermaid
flowchart LR
    P1["Weeks 1-2: Sprint 1\nSRS, DB Schema & Auth"] --> P2["Weeks 3-4: Sprint 2\nTicket CRUD, Assign & Status"]
    P2 --> P3["Weeks 5-6: Sprint 3\nDashboard, Pytest & Report"]
```

### 3.4 Effort Estimation (Basic COCOMO — Organic Mode)
For a small, familiar web application (~1.2 KLOC of Python/HTML/CSS):
* **Organic Constants:** $a = 2.4$, $b = 1.05$, $c = 2.5$, $d = 0.38$
* **Estimated Size:** $1.2\text{ KLOC}$
* **Effort ($E$):** $2.4 \times (1.2)^{1.05} \approx 2.91\text{ Person-Months}$
* **Development Time ($T$):** $2.5 \times (2.91)^{0.38} \approx 3.75\text{ Months}$ (compressed to 6 academic weeks with 4 parallel student contributors).

### 3.5 Risk Management Matrix
| Risk ID | Risk Description | Likelihood | Impact | Mitigation Strategy |
| :--- | :--- | :---: | :---: | :--- |
| **R-01** | Scope creep (extra features like email/SMS) | Medium | High | Freeze MVP scope in Sprint 1; defer extras to "Out of Scope". |
| **R-02** | Unauthorized role actions / broken state transitions | Medium | High | Enforce server-side `role_required` decorators and transition allow-lists; cover with `pytest`. |
| **R-03** | Team integration conflicts | Low | Medium | Split backend (`app.py`, `db.py`) and templates cleanly; use Git feature branches. |
| **R-04** | Demo failure due to empty database or missing internet | Low | High | Auto-seed demo users/tickets on startup and bundle local CSS (zero CDN dependency). |

---

## 4. System Design & UML Diagrams

### 4.1 Use Case Diagram
```mermaid
flowchart LR
    S["Student / Reporter"]
    A["Admin (Coordinator)"]
    T["Technician"]

    S --> UC1(["Register & Sign In"])
    S --> UC2(["Submit Maintenance Ticket"])
    S --> UC3(["Track Ticket & Comment"])
    S --> UC4(["Confirm Close / Reopen"])

    A --> UC1
    A --> UC5(["Filter Dashboard & View KPIs"])
    A --> UC6(["Assign Technician & Due Date"])
    A --> UC7(["Manage Campus Users"])

    T --> UC1
    T --> UC8(["View Assigned Queue"])
    T --> UC9(["Update Status & Resolution Notes"])
```

### 4.2 Entity-Relationship (ER) Diagram
```mermaid
erDiagram
    USERS {
        int id PK
        string name
        string email UK
        string password_hash
        string role
        string department
        string created_at
    }
    CATEGORIES {
        int id PK
        string name UK
        int sla_hours
    }
    TICKETS {
        int id PK
        string ticket_code UK
        string title
        string description
        string location
        string priority
        string status
        int category_id FK
        int reporter_id FK
        int assignee_id FK
        string due_date
        string resolution_notes
        int rating
        string created_at
        string updated_at
    }
    TICKET_LOGS {
        int id PK
        int ticket_id FK
        int actor_id FK
        string action
        string old_status
        string new_status
        string comment
        string created_at
    }

    USERS ||--o{ TICKETS : "reports"
    USERS ||--o{ TICKETS : "assigned_to"
    CATEGORIES ||--o{ TICKETS : "categorizes"
    TICKETS ||--o{ TICKET_LOGS : "has_audit_trail"
    USERS ||--o{ TICKET_LOGS : "performs"
```

### 4.3 Sequence Diagram (Ticket Lifecycle)
```mermaid
sequenceDiagram
    actor Student
    actor Admin
    actor Technician
    participant App as Flask App
    participant DB as SQLite DB

    Student->>App: POST /tickets/new
    App->>DB: INSERT ticket (status='Open') + ticket_log
    App-->>Student: Redirect to ticket_detail (CMP-XXXX)

    Admin->>App: POST /tickets/{id}/assign (technician, due_date)
    App->>DB: UPDATE ticket (status='Assigned') + ticket_log
    App-->>Admin: Confirmation flash

    Technician->>App: POST /tickets/{id}/status (In Progress -> Resolved)
    App->>DB: UPDATE ticket (status='Resolved', resolution_notes) + ticket_log
    App-->>Technician: Status updated

    Student->>App: POST /tickets/{id}/status (Closed, rating=5)
    App->>DB: UPDATE ticket (status='Closed', rating=5) + ticket_log
    App-->>Student: Ticket closed
```

### 4.4 Statechart Diagram (Ticket Status)
```mermaid
stateDiagram-v2
    [*] --> Open : Reporter submits ticket
    Open --> Assigned : Admin assigns technician
    Assigned --> In_Progress : Technician starts work
    In_Progress --> Resolved : Technician records fix
    Assigned --> Resolved : Quick fix by technician
    Resolved --> Closed : Reporter confirms & rates
    Resolved --> Open : Reporter reopens (not fixed)
    Closed --> [*]
```

---

## 5. Testing & Verification

Automated integration tests were implemented using `pytest` (`tests/test_app.py`) against an isolated temporary SQLite database.

### 5.1 Test Case Matrix
| Test ID | Test Function | Scenario Covered | Expected Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| **TC-01** | `test_redirect_unauthenticated_to_login` | Unauthenticated `GET /dashboard` | HTTP 302 redirect to `/login` | **PASS** |
| **TC-02** | `test_valid_and_invalid_login` | Invalid password vs. valid student login | Error flash on bad password; dashboard on valid | **PASS** |
| **TC-03** | `test_student_registration_and_duplicate_check` | Register new student & retry same email | Account created; duplicate email rejected | **PASS** |
| **TC-04** | `test_student_create_ticket_and_validation` | Empty fields vs. valid ticket submission | Validation error on empty; `CMP-1005` created | **PASS** |
| **TC-05** | `test_rbac_student_cannot_access_admin_or_assign` | Student accesses `/admin/users` or `/assign` | HTTP 403 Forbidden returned | **PASS** |
| **TC-06** | `test_full_ticket_lifecycle_assign_resolve_close` | Admin assigns → Tech resolves → Student closes (5★) | Full lifecycle & rating persisted | **PASS** |
| **TC-07** | `test_student_can_reopen_resolved_ticket` | Student reopens `Resolved` ticket `CMP-1004` | Status transitions back to `Open` | **PASS** |
| **TC-08** | `test_invalid_status_transition_blocked` | Student attempts to close an `Open` ticket | Transition blocked with error message | **PASS** |
| **TC-09** | `test_admin_can_create_technician_and_filter_dashboard` | Admin creates technician & filters `priority=High` | User created; only High-priority tickets shown | **PASS** |

### 5.2 Execution Summary
* **Command:** `.\.venv\Scripts\python -m pytest -v`
* **Result:** **9 passed in 7.56s** (0 failed, 0 skipped).
