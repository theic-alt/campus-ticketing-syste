# BMS INSTITUTE OF TECHNOLOGY AND MANAGEMENT
*(An Autonomous Institution, Affiliated to VTU, Belagavi)*  
Avalahalli, Doddaballapura Main Road, Bengaluru – 560119  

**DEPARTMENT OF ARTIFICIAL INTELLIGENCE AND MACHINE LEARNING**  
**2026-2027 / ODD SEM**

---

<div align="center">

## REPORT
### on
# “CAMPUSFIX: A ROLE-BASED CAMPUS ISSUE & MAINTENANCE TICKETING SYSTEM WITH COMMUNITY PRIORITY VOTING”

**Software Engineering and Project Management**  
*As a part of Comprehensive Continuous Assessment*

</div>

**Submitted by,**

| Section | AIML-3 | Submission Date | |
| :--- | :--- | :--- | :--- |

| Sl No | USN | Name |
| :---: | :--- | :--- |
| 1 | 1TD24AI1054 | Charvi G |
| 2 | 1BY24AI182 | V Sathya Sai |
| 3 | 1BY25AI412 | Hemanth A |
| 4 | 1TD24AI163 | Seeka Sumedh |

**Submitted to,**  
*[SEPM Course Faculty Name]*  
Department of Artificial Intelligence and Machine Learning, BMSIT&M

---

## Abstract

In large college campuses, maintenance and operational issues—ranging from broken classroom projectors, Wi-Fi outages, and electrical faults to parking, hostel, and academic facility concerns—are frequently reported through informal channels such as phone calls, paper registers, or messaging groups. These ad-hoc workflows result in lost requests, lack of accountability, and no transparent mechanism for students to signal urgent campus-wide disruptions.

This report presents **CampusFix**, an end-to-end **Campus Issue & Maintenance Ticketing System** engineered using **Python 3.14**, **Flask 3.1**, **SQLite3**, and **HTML5/CSS3**, following **Agile Scrum** project management practices. The system enforces strict Role-Based Access Control (RBAC) across three user classes: **Students**, **Technicians**, and **Admins (Maintenance Coordinators)**. Staff accounts use fixed institutional credentials (`@bmsit.in`), while students self-register using validated `@bmsit.in` college emails and strong password policies. Students can browse all campus issues and cast priority votes; once a ticket reaches **3 student votes**, its priority automatically escalates to **High** with an audit-log entry, while students are strictly prevented from editing or closing tickets. Verified through an automated **9-test `pytest` suite (9 passed)**, CampusFix demonstrates clean software engineering architecture, formal SRS specification, COCOMO effort estimation, UML modeling, and full-stack verification.

---

## 1. Project Proposal & Introduction

### 1.1 Problem Statement
Campus maintenance requests at engineering institutions are often tracked manually or via fragmented channels. Without a centralized ticketing system:
* Students have no visibility into whether an issue has been reported, assigned, or resolved.
* Multiple students report the same problem repeatedly instead of upvoting an existing issue.
* Maintenance coordinators lack SLA tracking, overdue alerts, and an immutable audit trail.

### 1.2 Objectives
1. **Centralized Issue Reporting:** Provide a web portal with **20 structured campus categories** (IT & Network, Electrical, Plumbing, Parking & Vehicles, Faculty / Teacher Report, Labs & Equipment, Security & Safety, Hostel & Housekeeping, etc.) and SLA targets.
2. **Institutional Access & Security:** Enforce `@bmsit.in` email validation and strong password rules for student registration, while maintaining fixed credentials for Admin and Technician staff.
3. **Community Priority Voting:** Allow students to view all campus issues and vote once per ticket, automatically escalating tickets to **High** priority at **3 votes**.
4. **Strict Workflow Governance:** Prevent students from editing or closing tickets; restrict status transitions (`Open` → `Assigned` → `In Progress` → `Resolved` → `Closed`) to authorized Technician and Admin roles.
5. **Auditability & Verification:** Record every action in `ticket_logs` and validate all workflows with automated `pytest` integration tests.

### 1.3 Team Role Allocation
| Sl No | USN | Name | Project Role | Key Responsibilities |
| :---: | :--- | :--- | :--- | :--- |
| 1 | 1TD24AI1054 | Charvi G | Project Manager & Backend Lead | Sprint planning, Flask routes (`app.py`), RBAC, COCOMO & Risk Matrix |
| 2 | 1BY24AI182 | V Sathya Sai | Database & QA Lead | SQLite schema (`db.py`), 20-category seeding, Pytest suite (`tests/test_app.py`) |
| 3 | 1BY25AI412 | Hemanth A | Frontend Developer | Jinja2 templates (`templates/`), responsive offline CSS (`static/style.css`) |
| 4 | 1TD24AI163 | Seeka Sumedh | Systems Analyst & Documentation | SRS, UML/Mermaid diagrams, WBS, Gantt chart, final SEPM report |

---

## 2. Software Requirements Specification (SRS)

### 2.1 User Classes & Permissions
1. **Student (`student`):** Self-registers with a valid `@bmsit.in` email and strong password; views all campus tickets; submits new tickets; votes on non-closed tickets (1 vote per ticket); posts comments. **Cannot** edit, assign, or close tickets.
2. **Admin (`admin`):** Uses fixed credentials (`admin@bmsit.in`); views all tickets and KPIs; assigns technicians and target due dates; transitions/closes/reopens tickets; views the campus user directory.
3. **Technician (`technician`):** Uses fixed credentials (`tech1@bmsit.in`, `tech2@bmsit.in`); views assigned work queue; updates status (`Assigned` → `In Progress` → `Resolved`) with resolution notes.

### 2.2 Functional Requirements
| ID | Requirement | Description |
| :--- | :--- | :--- |
| **FR-01** | Institutional Authentication | Users sign in with `@bmsit.in` email and salted hashed passwords (`werkzeug.security`). |
| **FR-02** | Student Self-Registration | Students register with a valid `@bmsit.in` email and password (≥ 8 chars, 1 uppercase, 1 lowercase, 1 digit). |
| **FR-03** | Fixed Staff Credentials | Admin and Technician accounts are pre-seeded with fixed credentials; `/admin/users` is read-only. |
| **FR-04** | Ticket Submission | Reporters create tickets across 20 campus categories with location, priority (`Low`, `Medium`, `High`), and description; auto-generates code `CMP-XXXX`. |
| **FR-05** | Campus-Wide Visibility & Filtering | Students and Admins view all campus tickets with search and filters (status, priority, category); Technicians view assigned tickets. |
| **FR-06** | Community Priority Voting | Students vote on non-closed tickets (`ticket_votes`); reaching **3 votes** auto-escalates priority to `High` and logs `Priority Escalated`. |
| **FR-07** | Technician Assignment | Admins assign a technician and target due date, transitioning `Open` → `Assigned`. |
| **FR-08** | Protected Lifecycle Transitions | Only Technicians and Admins can update ticket status (`/tickets/<id>/status`); student requests return HTTP `403`. |
| **FR-09** | Audit Trail & Comments | Every creation, assignment, priority escalation, status change, and comment is logged in `ticket_logs`. |

### 2.3 Non-Functional Requirements
* **NFR-01 (Security):** Salted password hashing, parameterized SQL queries, and server-side RBAC decorators (`@role_required`).
* **NFR-02 (Usability):** Clean, responsive UI with zero external CDN dependencies (runs offline on campus LAN).
* **NFR-03 (Performance):** Local SQLite queries and page renders complete under 200 ms.
* **NFR-04 (Reliability):** Foreign key constraints (`PRAGMA foreign_keys = ON`) and `CHECK` constraints enforce data integrity.

---

## 3. Project Management Plan

### 3.1 SDLC Methodology: Agile Scrum
Executed over **3 Sprints (2 weeks each = 6 weeks)**:
* **Sprint 1 (Weeks 1–2):** SRS, ER design, SQLite schema (`db.py`), `@bmsit.in` auth & registration validation.
* **Sprint 2 (Weeks 3–4):** Ticket submission (20 categories), Admin assignment, Technician status workflow, audit logging.
* **Sprint 3 (Weeks 5–6):** Campus-wide student view, community priority voting, strict RBAC lockdown, `pytest` suite, and SEPM report.

### 3.2 Work Breakdown Structure (WBS)
1. **1.0 Initiation & Planning** — Proposal, Scope, WBS, Gantt Chart, Risk Matrix
2. **2.0 Analysis & Design** — SRS, Use Case, ER, Sequence & Statechart Diagrams
3. **3.0 Implementation** — `db.py` (Schema & Seed), `app.py` (Routes & RBAC), `templates/` & `static/style.css`
4. **4.0 Quality Assurance** — `tests/test_app.py` (9 automated tests)
5. **5.0 Deployment & Handover** — GitHub repository, README, SEPM Report & Demo

### 3.3 Project Timeline (Gantt Chart)
| Task | W1 | W2 | W3 | W4 | W5 | W6 |
| :--- | :-: | :-: | :-: | :-: | :-: | :-: |
| Proposal, SRS & UML Design | █ | █ | | | | |
| DB Schema & `@bmsit.in` Auth (Sprint 1) | | █ | | | | |
| Ticket CRUD & Assignment (Sprint 2) | | | █ | █ | | |
| Voting, Filters & RBAC Lockdown (Sprint 3) | | | | | █ | |
| Automated Testing (`pytest`) & Bug Fixes | | | | | █ | █ |
| Final Report & Viva Demo | | | | | | █ |

```mermaid
flowchart LR
    P1["Weeks 1-2: Sprint 1\nSRS, DB Schema & @bmsit.in Auth"] --> P2["Weeks 3-4: Sprint 2\n20 Categories, CRUD & Assignment"]
    P2 --> P3["Weeks 5-6: Sprint 3\nVoting Escalation, Pytest & Report"]
```

### 3.4 Effort Estimation (Basic COCOMO — Organic Mode)
For a small web application (~1.4 KLOC of Python/HTML/CSS):
* **Organic Constants:** $a = 2.4$, $b = 1.05$, $c = 2.5$, $d = 0.38$
* **Estimated Size:** $1.4\text{ KLOC}$
* **Effort ($E$):** $2.4 \times (1.4)^{1.05} \approx 3.42\text{ Person-Months}$
* **Development Time ($T$):** $2.5 \times (3.42)^{0.38} \approx 3.99\text{ Months}$ (delivered in 6 academic weeks with 4 parallel team members).

### 3.5 Risk Management Matrix
| Risk ID | Risk Description | Likelihood | Impact | Mitigation Strategy |
| :--- | :--- | :---: | :---: | :--- |
| **R-01** | Unauthorized status edits or ticket closure by students | Medium | High | Restrict `/status` with `@role_required("admin", "technician")` and verify `403` in `pytest`. |
| **R-02** | Non-college users or weak passwords registering | Medium | Medium | Enforce `@bmsit.in` regex and 8+ char mixed-case+digit validation server-side. |
| **R-03** | Duplicate voting to artificially inflate priority | Low | Medium | Composite primary key `(ticket_id, user_id)` in `ticket_votes` limits 1 vote per student. |
| **R-04** | Demo failure due to empty DB or no internet | Low | High | Auto-seed fixed accounts, 20 categories, and sample tickets; bundle local CSS. |

---

## 4. System Design & UML Diagrams

### 4.1 Use Case Diagram
```mermaid
flowchart LR
    S["Student (@bmsit.in)"]
    A["Admin (Fixed ID)"]
    T["Technician (Fixed ID)"]

    S --> UC1(["Register & Sign In"])
    S --> UC2(["Submit Issue (20 Categories)"])
    S --> UC3(["View All Campus Issues & Comment"])
    S --> UC4(["Vote for High Priority"])

    A --> UC1
    A --> UC5(["Filter Dashboard & View KPIs"])
    A --> UC6(["Assign Technician & Due Date"])
    A --> UC7(["Close / Reopen Ticket"])

    T --> UC1
    T --> UC8(["View Assigned Queue"])
    T --> UC9(["Update Work Status & Notes"])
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
    TICKET_VOTES {
        int ticket_id PK,FK
        int user_id PK,FK
        string created_at
    }

    USERS ||--o{ TICKETS : "reports"
    USERS ||--o{ TICKETS : "assigned_to"
    CATEGORIES ||--o{ TICKETS : "categorizes"
    TICKETS ||--o{ TICKET_LOGS : "has_audit_trail"
    USERS ||--o{ TICKET_LOGS : "performs"
    TICKETS ||--o{ TICKET_VOTES : "receives"
    USERS ||--o{ TICKET_VOTES : "casts"
```

### 4.3 Sequence Diagram (Voting Escalation & Resolution)
```mermaid
sequenceDiagram
    actor Student
    actor Admin
    actor Technician
    participant App as Flask App
    participant DB as SQLite DB

    Student->>App: POST /tickets/{id}/vote
    App->>DB: INSERT ticket_votes + COUNT votes
    alt vote_count >= 3 and priority != 'High'
        App->>DB: UPDATE tickets SET priority='High' + log 'Priority Escalated'
    end
    App-->>Student: Vote recorded / Escalated to High

    Admin->>App: POST /tickets/{id}/assign (technician, due_date)
    App->>DB: UPDATE ticket (status='Assigned') + ticket_log
    App-->>Admin: Assigned

    Technician->>App: POST /tickets/{id}/status (In Progress -> Resolved)
    App->>DB: UPDATE ticket (status='Resolved', resolution_notes) + ticket_log
    App-->>Technician: Resolved

    Admin->>App: POST /tickets/{id}/status (Closed, rating=5)
    App->>DB: UPDATE ticket (status='Closed', rating=5) + ticket_log
    App-->>Admin: Ticket Closed
```

### 4.4 Statechart Diagram (Ticket Status)
```mermaid
stateDiagram-v2
    [*] --> Open : Student/Admin submits ticket
    Open --> Assigned : Admin assigns technician
    Assigned --> In_Progress : Technician starts work
    In_Progress --> Resolved : Technician records fix
    Assigned --> Resolved : Quick fix by technician
    Resolved --> Closed : Admin verifies & closes
    Resolved --> Open : Admin reopens
    Closed --> [*]
```

---

## 5. Testing & Verification

Automated integration tests were executed using `pytest` (`tests/test_app.py`) against an isolated temporary SQLite database.

### 5.1 Test Case Matrix
| Test ID | Test Function | Scenario Covered | Expected Result | Status |
| :--- | :--- | :--- | :--- | :---: |
| **TC-01** | `test_redirect_unauthenticated_to_login` | Unauthenticated `GET /dashboard` | HTTP 302 redirect to `/login` | **PASS** |
| **TC-02** | `test_valid_and_invalid_login` | Invalid password vs. valid `@bmsit.in` login | Error flash on bad password; dashboard on valid | **PASS** |
| **TC-03** | `test_student_registration_validation_and_duplicate_check` | Non-`@bmsit.in`, invalid email, weak password, valid & duplicate | Only valid `@bmsit.in` + strong password succeeds | **PASS** |
| **TC-04** | `test_student_create_ticket_and_validation` | Empty fields vs. valid ticket submission | Validation error on empty; `CMP-1005` created | **PASS** |
| **TC-05** | `test_rbac_student_cannot_access_admin_or_assign` | Student accesses `/admin/users` or `/assign` | HTTP 403 Forbidden returned | **PASS** |
| **TC-06** | `test_full_ticket_lifecycle_assign_resolve_close` | Admin assigns → Tech resolves → Admin closes (5★) | Full lifecycle & rating persisted | **PASS** |
| **TC-07** | `test_student_cannot_edit_or_close_ticket` | Student attempts to close or reopen a ticket | HTTP 403 Forbidden returned | **PASS** |
| **TC-08** | `test_student_can_view_all_tickets_and_vote_to_high_priority` | 3 students vote on a `Low` ticket | Ticket auto-escalates to `High` + audit log | **PASS** |
| **TC-09** | `test_admin_users_directory_and_filter_dashboard` | Admin views directory, POST blocked (405), filters `High` | Directory shown; staff fixed; filter accurate | **PASS** |

### 5.2 Execution Summary
* **Command:** `.\.venv\Scripts\python -m pytest -v`
* **Result:** **9 passed in 9.38s** (0 failed, 0 skipped).
