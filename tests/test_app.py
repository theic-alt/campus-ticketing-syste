import io
import os
import shutil
import tempfile
import pytest

from app import create_app


@pytest.fixture()
def client():
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    upload_dir = tempfile.mkdtemp(prefix="campus_uploads_")
    app = create_app({"TESTING": True, "DATABASE": db_path, "UPLOAD_FOLDER": upload_dir})
    with app.test_client() as client:
        yield client
    if os.path.exists(db_path):
        os.remove(db_path)
    shutil.rmtree(upload_dir, ignore_errors=True)


def login(client, email, password):
    return client.post(
        "/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def logout(client):
    return client.get("/logout", follow_redirects=True)


def test_redirect_unauthenticated_to_login(client):
    resp = client.get("/dashboard", follow_redirects=False)
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_valid_and_invalid_login(client):
    bad = login(client, "student@bmsit.in", "wrongpass")
    assert b"Invalid email or password" in bad.data

    good = login(client, "student@bmsit.in", "student123")
    assert b"Campus Issues" in good.data


def test_student_registration_validation_and_duplicate_check(client):
    # Non-@bmsit.in email rejected
    non_college = client.post(
        "/register",
        data={
            "name": "Priya Nair",
            "email": "priya@gmail.com",
            "department": "IT 5th Sem",
            "password": "Password123",
        },
        follow_redirects=True,
    )
    assert b"valid @bmsit.in college email address" in non_college.data

    # Invalid email rejected
    bad_email = client.post(
        "/register",
        data={
            "name": "Priya Nair",
            "email": "invalid-email",
            "department": "IT 5th Sem",
            "password": "Password123",
        },
        follow_redirects=True,
    )
    assert b"valid @bmsit.in college email address" in bad_email.data

    # Weak password rejected
    weak_pw = client.post(
        "/register",
        data={
            "name": "Priya Nair",
            "email": "priya@bmsit.in",
            "department": "IT 5th Sem",
            "password": "weak",
        },
        follow_redirects=True,
    )
    assert b"at least 8 characters" in weak_pw.data

    # Valid registration succeeds
    resp = client.post(
        "/register",
        data={
            "name": "Priya Nair",
            "email": "priya@bmsit.in",
            "department": "IT 5th Sem",
            "password": "Password123",
        },
        follow_redirects=True,
    )
    assert b"Registration successful" in resp.data

    # Duplicate email rejected
    dup = client.post(
        "/register",
        data={
            "name": "Priya Nair",
            "email": "priya@bmsit.in",
            "department": "IT 5th Sem",
            "password": "Password123",
        },
        follow_redirects=True,
    )
    assert b"already exists" in dup.data


def test_student_create_ticket_and_validation(client):
    login(client, "student@bmsit.in", "student123")

    bad = client.post(
        "/tickets/new",
        data={"title": "", "category_id": "1", "location": "", "priority": "High", "description": ""},
        follow_redirects=True,
    )
    assert b"Please fill in all required fields" in bad.data

    good = client.post(
        "/tickets/new",
        data={
            "title": "AC Leaking in Seminar Hall",
            "category_id": "2",
            "location": "Main Block - Seminar Hall",
            "priority": "High",
            "description": "Water dripping near the podium.",
        },
        follow_redirects=True,
    )
    assert b"AC Leaking in Seminar Hall" in good.data
    assert b"CMP-1005" in good.data


def test_rbac_student_cannot_access_admin_or_assign(client):
    login(client, "student@bmsit.in", "student123")
    assert client.get("/admin/users").status_code == 403
    assert client.post("/tickets/3/assign", data={"assignee_id": "2"}).status_code == 403


def test_full_ticket_lifecycle_assign_resolve_close(client):
    # 1. Admin assigns Open ticket #3 (CMP-1003) to Technician #2 (Rajesh Kumar)
    login(client, "admin@bmsit.in", "admin123")
    assign_resp = client.post(
        "/tickets/3/assign",
        data={"assignee_id": "2", "due_date": "2026-12-05"},
        follow_redirects=True,
    )
    assert b"Ticket assigned to Rajesh Kumar" in assign_resp.data
    logout(client)

    # 2. Technician moves ticket to In Progress, then Resolved
    login(client, "tech1@bmsit.in", "tech123")
    prog_resp = client.post(
        "/tickets/3/status",
        data={"new_status": "In Progress", "notes": "Ordered replacement regulator."},
        follow_redirects=True,
    )
    assert b"Ticket status updated to In Progress" in prog_resp.data

    res_resp = client.post(
        "/tickets/3/status",
        data={"new_status": "Resolved", "notes": "Installed new fan regulator and tested."},
        follow_redirects=True,
    )
    assert b"Ticket status updated to Resolved" in res_resp.data
    logout(client)

    # 3. Admin confirms resolution and closes with 5-star rating (students cannot close)
    login(client, "admin@bmsit.in", "admin123")
    close_resp = client.post(
        "/tickets/3/status",
        data={"new_status": "Closed", "rating": "5", "notes": "Verified and closed."},
        follow_redirects=True,
    )
    assert b"Ticket status updated to Closed" in close_resp.data
    assert b"5 / 5" in close_resp.data


def test_student_cannot_edit_or_close_ticket(client):
    # Student gets 403 when trying to change ticket status or close a resolved ticket
    login(client, "student@bmsit.in", "student123")
    close_resp = client.post(
        "/tickets/4/status",
        data={"new_status": "Closed"},
    )
    assert close_resp.status_code == 403

    reopen_resp = client.post(
        "/tickets/4/status",
        data={"new_status": "Open"},
    )
    assert reopen_resp.status_code == 403


def test_student_can_view_all_tickets_and_vote_to_high_priority(client):
    # Register two more students so 3 students can vote on Low-priority ticket #4 (CMP-1004)
    for idx, email in enumerate(("s2@bmsit.in", "s3@bmsit.in"), start=2):
        client.post(
            "/register",
            data={
                "name": f"Student {idx}",
                "email": email,
                "department": "CSE",
                "password": "Password123",
            },
        )

    # Student 1 votes on ticket #4
    login(client, "student@bmsit.in", "student123")
    dash = client.get("/dashboard")
    assert b"CMP-1004" in dash.data
    v1 = client.post("/tickets/4/vote", follow_redirects=True)
    assert b"1/3 votes for High priority" in v1.data
    logout(client)

    # Student 2 votes on ticket #4
    login(client, "s2@bmsit.in", "Password123")
    v2 = client.post("/tickets/4/vote", follow_redirects=True)
    assert b"2/3 votes for High priority" in v2.data
    logout(client)

    # Student 3 votes on ticket #4 -> escalates to High priority!
    login(client, "s3@bmsit.in", "Password123")
    v3 = client.post("/tickets/4/vote", follow_redirects=True)
    assert b"escalated to High priority" in v3.data
    assert b"Priority Escalated" in v3.data


def test_admin_users_directory_and_filter_dashboard(client):
    login(client, "admin@bmsit.in", "admin123")
    resp = client.get("/admin/users")
    assert resp.status_code == 200
    assert b"Fixed Staff Accounts" in resp.data

    # Staff accounts are fixed; POST to /admin/users is not allowed
    post_resp = client.post("/admin/users", data={"name": "X"})
    assert post_resp.status_code == 405

    filtered = client.get("/dashboard?priority=High")
    assert b"CMP-1001" in filtered.data
    assert b"CMP-1004" not in filtered.data


def test_ticket_photo_upload_and_invalid_extension(client):
    login(client, "student@bmsit.in", "student123")

    # Reject disallowed extension
    bad = client.post(
        "/tickets/new",
        data={
            "title": "Bad Upload",
            "category_id": "1",
            "location": "Lab 1",
            "priority": "Low",
            "description": "Testing invalid file.",
            "photo": (io.BytesIO(b"not an image"), "malware.exe"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Only PNG, JPG, JPEG, or WEBP" in bad.data

    # Accept valid PNG upload
    good = client.post(
        "/tickets/new",
        data={
            "title": "Broken Chair Photo",
            "category_id": "4",
            "location": "Room 101",
            "priority": "Low",
            "description": "Leg is bent.",
            "photo": (io.BytesIO(b"\x89PNG\r\n\x1a\nfake"), "chair.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Broken Chair Photo" in good.data
    assert b"chair.png" in good.data


def test_student_dashboard_tabs_help_and_api_tickets(client):
    login(client, "student@bmsit.in", "student123")
    client.post("/tickets/3/vote", follow_redirects=True)

    voted_tab = client.get("/dashboard?tab=voted")
    assert b"CMP-1003" in voted_tab.data
    assert b"CMP-1004" not in voted_tab.data

    mine_tab = client.get("/dashboard?tab=mine")
    assert b"CMP-1001" in mine_tab.data

    help_resp = client.get("/help")
    assert help_resp.status_code == 200
    assert b"Parking &amp; Vehicles" in help_resp.data

    api_resp = client.get("/api/tickets")
    assert api_resp.status_code == 200
    payload = api_resp.get_json()
    assert payload["total"] >= 4
    assert "status_counts" in payload
    assert any(t["ticket_code"] == "CMP-1001" for t in payload["tickets"])


# ---------------------------------------------------------------------------
# Analytics (/analytics) and activity feed (/activity)
# ---------------------------------------------------------------------------
def _close_ticket(client, ticket_id, rating, assignee_id=2):
    """Admin assigns, then closes a ticket with a star rating."""
    login(client, "admin@bmsit.in", "admin123")
    client.post(
        f"/tickets/{ticket_id}/assign",
        data={"assignee_id": str(assignee_id), "due_date": ""},
        follow_redirects=True,
    )
    client.post(
        f"/tickets/{ticket_id}/status",
        data={"new_status": "Closed", "rating": str(rating), "notes": "Done."},
        follow_redirects=True,
    )
    logout(client)


def test_analytics_requires_admin(client):
    # Anonymous -> redirected to login
    anon = client.get("/analytics", follow_redirects=False)
    assert anon.status_code == 302
    assert "/login" in anon.headers["Location"]

    # Student and technician -> 403
    login(client, "student@bmsit.in", "student123")
    assert client.get("/analytics").status_code == 403
    logout(client)
    login(client, "tech1@bmsit.in", "tech123")
    assert client.get("/analytics").status_code == 403
    logout(client)

    # Admin -> 200
    login(client, "admin@bmsit.in", "admin123")
    assert client.get("/analytics").status_code == 200


def test_analytics_counts_by_category_and_status(client):
    login(client, "admin@bmsit.in", "admin123")
    resp = client.get("/analytics")
    html = resp.data.decode()
    assert "Tickets by Category" in html
    assert "IT &amp; Network" in html
    assert "Electrical" in html
    # Seed data: 4 tickets total (Open 1, Assigned 1, In Progress 1, Resolved 1)
    assert "Total Tickets" in html

    from db import get_ticket_counts_by_category, get_ticket_counts_by_status
    import sqlite3

    # Verify query helpers directly against the app's DB
    db_path = client.application.config["DATABASE"]
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cats = {r["category"]: r["ticket_count"] for r in get_ticket_counts_by_category(conn)}
    statuses = {r["status"]: r["ticket_count"] for r in get_ticket_counts_by_status(conn)}
    conn.close()
    assert cats["IT & Network"] == 2
    assert cats["Electrical"] == 1
    assert cats["Plumbing"] == 1
    assert statuses == {
        "Open": 1,
        "Assigned": 1,
        "In Progress": 1,
        "Resolved": 1,
        "Closed": 0,
    }


def test_analytics_top_voted_issues(client):
    # No votes yet
    login(client, "admin@bmsit.in", "admin123")
    assert b"No votes have been cast yet." in client.get("/analytics").data
    logout(client)

    # Student votes on ticket 3 (CMP-1003)
    login(client, "student@bmsit.in", "student123")
    client.post("/tickets/3/vote", follow_redirects=True)
    logout(client)

    login(client, "admin@bmsit.in", "admin123")
    html = client.get("/analytics").data.decode()
    assert "Top-Voted Issues" in html
    assert "CMP-1003" in html
    assert "No votes have been cast yet." not in html


def test_analytics_average_technician_ratings(client):
    # Before any closed tickets: technicians listed with no ratings
    login(client, "admin@bmsit.in", "admin123")
    before = client.get("/analytics").data
    assert b"No ratings yet" in before
    logout(client)

    # Tech 1 (id 2) closes tickets rated 5 and 3 -> average 4.00
    _close_ticket(client, 1, rating=5, assignee_id=2)
    _close_ticket(client, 2, rating=3, assignee_id=2)
    # Tech 2 (id 3) closes ticket rated 2 -> average 2.00
    _close_ticket(client, 4, rating=2, assignee_id=3)

    login(client, "admin@bmsit.in", "admin123")
    html = client.get("/analytics").data.decode()
    assert "Rajesh Kumar" in html
    assert "4.00 / 5" in html
    assert "2.00 / 5" in html

    from db import get_technician_ratings
    import sqlite3

    conn = sqlite3.connect(client.application.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    ratings = {r["name"]: (r["avg_rating"], r["rated_count"]) for r in get_technician_ratings(conn)}
    conn.close()
    assert ratings["Rajesh Kumar"] == (4.0, 2)
    assert ratings["Vikram Patel"] == (2.0, 1)


def test_analytics_ratings_ignore_unclosed_tickets(client):
    # A rating on a ticket that is not Closed must not be counted.
    import sqlite3
    from db import get_technician_ratings

    conn = sqlite3.connect(client.application.config["DATABASE"])
    conn.row_factory = sqlite3.Row
    conn.execute("UPDATE tickets SET rating = 5 WHERE id = 1")  # In Progress, tech 2 (id=2)
    conn.commit()
    ratings = {r["name"]: r["avg_rating"] for r in get_technician_ratings(conn)}
    conn.close()
    assert ratings["Rajesh Kumar"] is None


def test_activity_requires_student_login(client):
    anon = client.get("/activity", follow_redirects=False)
    assert anon.status_code == 302
    assert "/login" in anon.headers["Location"]

    login(client, "admin@bmsit.in", "admin123")
    assert client.get("/activity").status_code == 403
    logout(client)

    login(client, "student@bmsit.in", "student123")
    resp = client.get("/activity")
    assert resp.status_code == 200
    assert b"My Activity Feed" in resp.data


def test_activity_feed_shows_reported_tickets_logs(client):
    # Seed student (id 4) reported all 4 seeded tickets -> sees their logs
    login(client, "student@bmsit.in", "student123")
    html = client.get("/activity").data.decode()
    assert "CMP-1001" in html
    assert "CMP-1004" in html
    assert "Ticket Resolved" in html
    assert "Reported by you" in html


def test_activity_feed_includes_voted_and_excludes_unrelated_tickets(client):
    # New student reports nothing and votes on nothing -> empty feed
    client.post(
        "/register",
        data={
            "name": "Priya Nair",
            "email": "priya@bmsit.in",
            "department": "IT 5th Sem",
            "password": "Password123",
        },
        follow_redirects=True,
    )
    login(client, "priya@bmsit.in", "Password123")
    empty = client.get("/activity").data.decode()
    assert "No activity yet" in empty
    assert "CMP-1003" not in empty

    # Vote on ticket 3 -> its logs appear, other tickets still excluded
    client.post("/tickets/3/vote", follow_redirects=True)
    voted = client.get("/activity").data.decode()
    assert "CMP-1003" in voted
    assert "Voted" in voted
    assert "CMP-1001" not in voted
    assert "No activity yet" not in voted


def test_activity_feed_shows_newest_first(client):
    login(client, "student@bmsit.in", "student123")
    client.post(
        "/tickets/3/comment",
        data={"comment": "Any update on the sparking regulator?"},
        follow_redirects=True,
    )
    html = client.get("/activity").data.decode()
    assert "Any update on the sparking regulator?" in html
    # The brand-new comment is the most recent log, so it renders first.
    assert html.index("Any update on the sparking regulator?") < html.index("Initial report submitted.")
