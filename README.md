# CampusFix — Campus Issue & Maintenance Ticketing System

A lightweight **Software Engineering & Project Management (SEPM)** 5th-semester course project built with **Python (Flask)**, **SQLite**, and **HTML/CSS**.

## Features
- **Role-Based Access Control (RBAC):** Student/Reporter, Admin (Maintenance Coordinator), and Technician.
- **Full Ticket Lifecycle:** `Open` → `Assigned` → `In Progress` → `Resolved` → `Closed` (with Reopen & 1–5★ Rating).
- **Dashboard & Filtering:** Role-scoped summary metrics (Total, Open/Assigned, In Progress, Resolved/Closed, Overdue) and search/filter by status, priority, and category.
- **Audit Trail:** Every status change, assignment, and comment is recorded in `ticket_logs`.

## Quick Start (Windows PowerShell)
```powershell
cd C:\Users\sumed\.gemini\antigravity\scratch\campus-ticketing-system
.\.venv\Scripts\python app.py
```
Then open `http://127.0.0.1:5000` in your browser.

## Demo Accounts
| Role | Email | Password |
| :--- | :--- | :--- |
| Admin | `admin@campus.edu` | `admin123` |
| Technician | `tech1@campus.edu` | `tech123` |
| Student | `student@campus.edu` | `student123` |

## Running Automated Tests
```powershell
.\.venv\Scripts\pytest -v
```

## Documentation
- Complete SEPM Report (Proposal, SRS, WBS, Gantt, COCOMO, Risk Matrix, UML Diagrams, Test Cases): [docs/SEPM_Project_Report.md](docs/SEPM_Project_Report.md)
