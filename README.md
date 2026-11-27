# CampusFix — Campus Issue & Maintenance Ticketing System

A lightweight **Software Engineering & Project Management (SEPM)** 5th-semester course project built with **Python (Flask)**, **SQLite**, and **HTML/CSS**.

## Features
- **BMSIT&M Institutional Auth (`@bmsit.in`):** Fixed Admin & Technician credentials; student self-registration with `@bmsit.in` email and strong password validation.
- **20 Campus Categories & Photo Upload:** Report issues across 20 categories with optional `.png`/`.jpg`/`.jpeg`/`.webp` photo attachments.
- **Community Priority Voting:** Students view all campus issues (with *All Issues*, *My Reports*, and *My Votes* tabs) and vote; **3 votes** auto-escalates a ticket to **High** priority.
- **Strict RBAC & Audit Trail:** Students cannot edit or close tickets; every action is logged in `ticket_logs`.
- **Help & JSON API:** `/help` lists all 20 category SLAs; `/api/tickets` exposes a read-only JSON summary of campus tickets.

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
