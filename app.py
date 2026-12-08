import csv
import io
import os
import re
import uuid
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    make_response,
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)import csv
import io
import os
import re
import uuid
from datetime import datetime, timedelta
from functools import wraps
from flask import (
    make_response,
    Flask,
    abort,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from db import (
    DEFAULT_DB_PATH,
    get_db_connection,
    get_student_activity,
    get_technician_ratings,
    get_ticket_counts_by_category,
    get_ticket_counts_by_status,
    get_top_voted_tickets,
    init_db,
)

VALID_PRIORITIES = ("Low", "Medium", "High")
VALID_ROLES = ("student", "admin", "technician")
HIGH_PRIORITY_VOTE_THRESHOLD = 3
# Whitelisted dashboard sort orders (values go into SQL, never raw user input).
SORT_OPTIONS = {
    "votes": "vote_count DESC, t.created_at DESC",
    "newest": "t.created_at DESC, t.id DESC",
    "priority": (
        "CASE t.priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 "
        "WHEN 'Low' THEN 3 ELSE 4 END, t.created_at DESC"
    ),
}
DEFAULT_SORT = "newest"
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@bmsit\.in$")


def is_allowed_image(filename: str) -> bool:
    """Return True if filename has an allowed image extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def is_valid_email(email: str) -> bool:
    """Validate BMSIT college email format (@bmsit.in)."""
    return bool(EMAIL_REGEX.match(email))


def validate_password(password: str):
    """Return an error message if password does not meet strength rules, else None."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return "Password must include at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return "Password must include at least one lowercase letter."
    if not re.search(r"\d", password):
        return "Password must include at least one number."
    return None


def create_app(test_config=None):
    """Application factory for the Campus Issue & Maintenance Ticketing System."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY", "dev-campus-ticketing-secret-key"),
        DATABASE=DEFAULT_DB_PATH,
        UPLOAD_FOLDER=os.path.join(
            os.path.dirname(__file__), "static", "uploads"),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    init_db(app.config["DATABASE"], seed=True)

    def get_db():
        if "db" not in g:
            g.db = get_db_connection(app.config["DATABASE"])
        return g.db

    @app.teardown_appcontext
    def close_db(exception=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.before_request
    def load_logged_in_user():
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            g.user = (
                get_db()
                .execute(
                    "SELECT id, name, email, role, department FROM users WHERE id = ?",
                    (user_id,),
                )
                .fetchone()
            )

    def login_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if g.user is None:
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("login"))
            return view(**kwargs)

        return wrapped_view

    def role_required(*roles):
        def decorator(view):
            @wraps(view)
            def wrapped_view(**kwargs):
                if g.user is None:
                    flash("Please sign in to continue.", "warning")
                    return redirect(url_for("login"))
                if g.user["role"] not in roles:
                    abort(403)
                return view(**kwargs)

            return wrapped_view

        return decorator

    @app.route("/")
    def index():
        if g.user:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=("GET", "POST"))
    def login():
        if g.user:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            db = get_db()
            user = db.execute(
                "SELECT * FROM users WHERE lower(email) = ?", (email,)
            ).fetchone()

            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Invalid email or password.", "danger")
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash(f"Welcome back, {user['name']}!", "success")
                return redirect(url_for("dashboard"))
        return render_template("login.html")

    @app.route("/register", methods=("GET", "POST"))
    def register():
        if g.user:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            department = request.form.get(
                "department", "").strip() or "General"
            password = request.form.get("password", "")

            if not name or not is_valid_email(email):
                flash(
                    "Please enter your full name and a valid @bmsit.in college email address.", "danger")
            elif (pw_error := validate_password(password)) is not None:
                flash(pw_error, "danger")
            else:
                db = get_db()
                existing = db.execute(
                    "SELECT id FROM users WHERE lower(email) = ?", (email,)
                ).fetchone()
                if existing:
                    flash("An account with this email already exists.", "danger")
                else:
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    db.execute(
                        """
                        INSERT INTO users (name, email, password_hash, role, department, created_at)
                        VALUES (?, ?, ?, 'student', ?, ?)
                        """,
                        (name, email, generate_password_hash(
                            password), department, now),
                    )
                    db.commit()
                    flash("Registration successful! Please sign in.", "success")
                    return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        db = get_db()
        status_filter = request.args.get("status", "").strip()
        priority_filter = request.args.get("priority", "").strip()
        category_filter = request.args.get("category", "").strip()
        search_q = request.args.get("q", "").strip()
        tab = request.args.get("tab", "all").strip()
        sort_key = request.args.get("sort", DEFAULT_SORT).strip()
        if sort_key not in SORT_OPTIONS:
            sort_key = DEFAULT_SORT

        base_query = """
            SELECT t.*, c.name AS category_name,
                   r.name AS reporter_name,
                   a.name AS assignee_name,
                   (SELECT COUNT(*) FROM ticket_votes v WHERE v.ticket_id = t.id) AS vote_count,
                   EXISTS(SELECT 1 FROM ticket_votes v WHERE v.ticket_id = t.id AND v.user_id = ?) AS user_voted
            FROM tickets t
            JOIN categories c ON t.category_id = c.id
            JOIN users r ON t.reporter_id = r.id
            LEFT JOIN users a ON t.assignee_id = a.id
        """
        conditions = []
        params = [g.user["id"]]

        if g.user["role"] == "technician":
            conditions.append("t.assignee_id = ?")
            params.append(g.user["id"])
        elif g.user["role"] == "student":
            if tab == "mine":
                conditions.append("t.reporter_id = ?")
                params.append(g.user["id"])
            elif tab == "voted":
                conditions.append(
                    "EXISTS(SELECT 1 FROM ticket_votes v WHERE v.ticket_id = t.id AND v.user_id = ?)"
                )
                params.append(g.user["id"])

        if status_filter:
            conditions.append("t.status = ?")
            params.append(status_filter)
        if priority_filter:
            conditions.append("t.priority = ?")
            params.append(priority_filter)
        if category_filter:
            conditions.append("t.category_id = ?")
            params.append(int(category_filter))
        if search_q:
            conditions.append(
                "(t.title LIKE ? OR t.ticket_code LIKE ? OR t.location LIKE ?)")
            like_q = f"%{search_q}%"
            params.extend([like_q, like_q, like_q])

        where_clause = (" WHERE " + " AND ".join(conditions)
                        ) if conditions else ""
        tickets = db.execute(
            base_query + where_clause + " ORDER BY " + SORT_OPTIONS[sort_key], params
        ).fetchall()

        # Role-scoped summary metrics
        scope_cond = ""
        scope_params = []
        if g.user["role"] == "technician":
            scope_cond = "WHERE assignee_id = ?"
            scope_params = [g.user["id"]]

        all_scoped = db.execute(
            f"SELECT status, due_date FROM tickets {scope_cond}", scope_params
        ).fetchall()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today_str = datetime.now().strftime("%Y-%m-%d")
        stats = {
            "total": len(all_scoped),
            "open": sum(1 for t in all_scoped if t["status"] in ("Open", "Assigned")),
            "in_progress": sum(1 for t in all_scoped if t["status"] == "In Progress"),
            "resolved": sum(1 for t in all_scoped if t["status"] in ("Resolved", "Closed")),
            "overdue": sum(
                1
                for t in all_scoped
                if t["due_date"]
                and t["due_date"] < now_str
                and t["status"] not in ("Resolved", "Closed")
            ),
        }

        categories = db.execute(
            "SELECT id, name FROM categories ORDER BY name").fetchall()
        technicians = db.execute(
            "SELECT id, name, department FROM users WHERE role = 'technician' ORDER BY name"
        ).fetchall()

        return render_template(
            "dashboard.html",
            tickets=tickets,
            stats=stats,
            categories=categories,
            technicians=technicians,
            today_str=today_str,
            now_str=now_str,
            tab=tab,
            sort=sort_key,
            filters={
                "status": status_filter,
                "priority": priority_filter,
                "category": category_filter,
                "q": search_q,
            },
        )

    @app.route("/admin/tickets/export")
    @login_required
    @role_required("admin")
    def export_tickets():
        db = get_db()

        status_filter = request.args.get("status", "").strip()
        priority_filter = request.args.get("priority", "").strip()
        category_filter = request.args.get("category", "").strip()
        search_q = request.args.get("q", "").strip()

        query = """
            SELECT t.ticket_code, t.title, t.description, t.location,
                   t.priority, t.status, c.name AS category_name,
                   r.name AS reporter_name, a.name AS assignee_name,
                   t.due_date, t.created_at, t.updated_at
            FROM tickets t
            JOIN categories c ON t.category_id = c.id
            JOIN users r ON t.reporter_id = r.id
            LEFT JOIN users a ON t.assignee_id = a.id
        """

        conditions = []
        params = []

        if status_filter:
            conditions.append("t.status = ?")
            params.append(status_filter)

        if priority_filter:
            conditions.append("t.priority = ?")
            params.append(priority_filter)

        if category_filter:
            conditions.append("t.category_id = ?")
            params.append(int(category_filter))

        if search_q:
            conditions.append(
                "(t.title LIKE ? OR t.ticket_code LIKE ? OR t.location LIKE ?)"
            )
            like_q = f"%{search_q}%"
            params.extend([like_q, like_q, like_q])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY t.updated_at DESC"

        tickets = db.execute(query, params).fetchall()

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Ticket Code", "Title", "Description", "Location",
            "Priority", "Status", "Category", "Reporter",
            "Assignee", "Due Date", "Created At", "Updated At"
        ])

        for ticket in tickets:
            writer.writerow([
                ticket["ticket_code"], ticket["title"],
                ticket["description"], ticket["location"],
                ticket["priority"], ticket["status"],
                ticket["category_name"], ticket["reporter_name"],
                ticket["assignee_name"], ticket["due_date"],
                ticket["created_at"], ticket["updated_at"]
            ])

        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = (
            "attachment; filename=campus_tickets.csv"
        )
        response.headers["Content-Type"] = "text/csv; charset=utf-8"

        return response

    @app.route("/tickets/new", methods=("GET", "POST"))
    @role_required("student", "admin")
    def ticket_new():
        db = get_db()
        categories = db.execute(
            "SELECT id, name, sla_hours FROM categories ORDER BY name").fetchall()

        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            location = request.form.get("location", "").strip()
            priority = request.form.get("priority", "Medium")
            category_id = request.form.get("category_id", "")

            if not title or not description or not location or priority not in VALID_PRIORITIES or not category_id:
                flash("Please fill in all required fields.", "danger")
            else:
                duplicate = db.execute(
                    """
                    SELECT id, ticket_code, title, status
                    FROM tickets
                    WHERE category_id = ?
                      AND LOWER(TRIM(location)) = LOWER(TRIM(?))
                      AND status IN ('Open', 'Assigned', 'In Progress')
                    LIMIT 1
                    """,
                    (int(category_id), location),
                ).fetchone()

                if duplicate:
                    flash(
                        f"Similar issue already exists: {duplicate['ticket_code']} "
                        f"({duplicate['title']}). Please check the existing ticket "
                        "before submitting another.",
                        "warning",
                    )
                    return render_template("ticket_new.html", categories=categories)

                photo = request.files.get("photo")
                image_filename = None
                photo = request.files.get("photo")
                image_filename = None
                if photo and photo.filename:
                    if not is_allowed_image(photo.filename):
                        flash(
                            "Only PNG, JPG, JPEG, or WEBP images are allowed.", "danger")
                        return render_template("ticket_new.html", categories=categories)
                    safe_name = secure_filename(photo.filename)
                    image_filename = f"{uuid.uuid4().hex[:8]}_{safe_name}"
                    photo.save(os.path.join(
                        app.config["UPLOAD_FOLDER"], image_filename))

                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                next_num = (
                    db.execute(
                        "SELECT COALESCE(MAX(id), 0) + 1001 FROM tickets").fetchone()[0]
                )
                ticket_code = f"CMP-{next_num}"
                sla_hours = db.execute(
                    "SELECT sla_hours FROM categories WHERE id = ?",
                    (int(category_id),)
                ).fetchone()["sla_hours"]

                due_date = (
                    datetime.now() + timedelta(hours=sla_hours)
                ).strftime("%Y-%m-%d %H:%M:%S")

                cur = db.execute(
                    """
                    INSERT INTO tickets (
                        ticket_code, title, description, location, priority,
                        status, category_id, reporter_id, image_filename,
                        due_date, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, 'Open', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ticket_code,
                        title,
                        description,
                        location,
                        priority,
                        int(category_id),
                        g.user["id"],
                        image_filename,
                        due_date,
                        now,
                        now,
                    ),

                )
                ticket_id = cur.lastrowid
                db.execute(
                    """
                    INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
                    VALUES(?, ?, 'Ticket Created', NULL, 'Open', 'Issue submitted.', ?)
                    """,
                    (ticket_id, g.user["id"], now),
                )
                db.commit()
                flash(f"Ticket {ticket_code} created successfully!", "success")
                return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        return render_template("ticket_new.html", categories=categories)

    def _get_authorized_ticket(ticket_id: int):
        db = get_db()
        ticket = db.execute(
            """
            SELECT t.*, c.name AS category_name, c.sla_hours,
                   r.name AS reporter_name, r.email AS reporter_email,
                   a.name AS assignee_name
            FROM tickets t
            JOIN categories c ON t.category_id=c.id
            JOIN users r ON t.reporter_id=r.id
            LEFT JOIN users a ON t.assignee_id=a.id
            WHERE t.id=?
            """,
            (ticket_id,),
        ).fetchone()
        if ticket is None:
            abort(404)
        if g.user["role"] == "technician" and ticket["assignee_id"] != g.user["id"]:
            abort(403)
        return ticket

    @app.route("/tickets/<int:ticket_id>")
    @login_required
    def ticket_detail(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        db = get_db()
        logs = db.execute(
            """
            SELECT l.*, u.name AS actor_name, u.role AS actor_role
            FROM ticket_logs l
            JOIN users u ON l.actor_id=u.id
            WHERE l.ticket_id=?
            ORDER BY l.created_at ASC, l.id ASC
            """,
            (ticket_id,),
        ).fetchall()
        vote_count = db.execute(
            "SELECT COUNT(*) FROM ticket_votes WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()[0]
        user_voted = bool(
            db.execute(
                "SELECT 1 FROM ticket_votes WHERE ticket_id = ? AND user_id = ?",
                (ticket_id, g.user["id"]),
            ).fetchone()
        )
        technicians = db.execute(
            """
    SELECT u.id, u.name, u.department,
           COUNT(t.id) AS workload
    FROM users u
    LEFT JOIN tickets t
        ON t.assignee_id = u.id
        AND t.status IN ('Assigned', 'In Progress')
    WHERE u.role = 'technician'
    GROUP BY u.id, u.name, u.department
    ORDER BY u.name
    """
        ).fetchall()
        return render_template(
            "ticket_detail.html",
            ticket=ticket,
            logs=logs,
            technicians=technicians,
            vote_count=vote_count,
            user_voted=user_voted,
            vote_threshold=HIGH_PRIORITY_VOTE_THRESHOLD,
        )

    @app.route("/tickets/<int:ticket_id>/vote", methods=("POST",))
    @role_required("student")
    def ticket_vote(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        if ticket["status"] == "Closed":
            flash("Closed tickets cannot be voted on.", "warning")
            return redirect(request.referrer or url_for("ticket_detail", ticket_id=ticket_id))

        db = get_db()
        existing = db.execute(
            "SELECT 1 FROM ticket_votes WHERE ticket_id = ? AND user_id = ?",
            (ticket_id, g.user["id"]),
        ).fetchone()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if existing:
            db.execute(
                "DELETE FROM ticket_votes WHERE ticket_id = ? AND user_id = ?",
                (ticket_id, g.user["id"]),
            )
            db.commit()
            flash("Your vote was removed.", "info")
        else:
            db.execute(
                "INSERT INTO ticket_votes (ticket_id, user_id, created_at) VALUES (?, ?, ?)",
                (ticket_id, g.user["id"], now),
            )
            vote_count = db.execute(
                "SELECT COUNT(*) FROM ticket_votes WHERE ticket_id = ?", (ticket_id,)
            ).fetchone()[0]
            if vote_count >= HIGH_PRIORITY_VOTE_THRESHOLD and ticket["priority"] != "High":
                db.execute(
                    "UPDATE tickets SET priority = 'High', updated_at = ? WHERE id = ?",
                    (now, ticket_id),
                )
                db.execute(
                    """
                    INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
                    VALUES(?, ?, 'Priority Escalated', ?, ?, ?, ?)
                    """,
                    (
                        ticket_id,
                        g.user["id"],
                        ticket["status"],
                        ticket["status"],
                        f"Automatically escalated to High priority after reaching {vote_count} student votes.",
                        now,
                    ),
                )
                flash(
                    f"Vote recorded! Ticket reached {vote_count} votes and was escalated to High priority.",
                    "success",
                )
            else:
                flash(
                    f"Vote recorded! ({vote_count}/{HIGH_PRIORITY_VOTE_THRESHOLD} votes for High priority)",
                    "success",
                )
            db.commit()

        return redirect(request.referrer or url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/tickets/<int:ticket_id>/assign", methods=("POST",))
    @role_required("admin")
    def ticket_assign(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        assignee_id = request.form.get("assignee_id", "").strip()
        due_date = request.form.get("due_date", "").strip() or None

        if not assignee_id:
            flash("Please select a technician.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        db = get_db()
        tech = db.execute(
            "SELECT id, name FROM users WHERE id = ? AND role = 'technician'",
            (int(assignee_id),),
        ).fetchone()
        if tech is None:
            flash("Selected technician not found.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_status = "Assigned" if ticket["status"] == "Open" else ticket["status"]
        db.execute(
            """
            UPDATE tickets
            SET assignee_id=?, due_date=?, status=?, updated_at=?
            WHERE id=?
            """,
            (tech["id"], due_date, new_status, now, ticket_id),
        )
        db.execute(
            """
            INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
            VALUES(?, ?, 'Ticket Assigned', ?, ?, ?, ?)
            """,
            (
                ticket_id,
                g.user["id"],
                ticket["status"],
                new_status,
                f"Assigned to {tech['name']}" +
                (f" (Due: {due_date})" if due_date else ""),
                now,
            ),
        )
        db.commit()
        flash(f"Ticket assigned to {tech['name']}.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/tickets/<int:ticket_id>/status", methods=("POST",))
    @role_required("admin", "technician")
    def ticket_status(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        new_status = request.form.get("new_status", "").strip()
        notes = request.form.get("notes", "").strip()
        rating_raw = request.form.get("rating", "").strip()

        role = g.user["role"]
        current = ticket["status"]

        allowed = {
            "technician": {
                "Assigned": ["In Progress", "Resolved"],
                "In Progress": ["Resolved"],
            },
            "admin": {
                "Open": ["In Progress", "Resolved", "Closed"],
                "Assigned": ["In Progress", "Resolved", "Closed"],
                "In Progress": ["Resolved", "Closed"],
                "Resolved": ["Closed", "Open"],
            },
        }

        if new_status not in allowed.get(role, {}).get(current, []):
            flash(
                f"Transition from {current} to {new_status} is not allowed for your role.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        rating = ticket["rating"]
        if rating_raw and new_status == "Closed":
            try:
                r_val = int(rating_raw)
                if 1 <= r_val <= 5:
                    rating = r_val
            except ValueError:
                pass

        resolution_notes = ticket["resolution_notes"]
        if new_status == "Resolved" and notes:
            resolution_notes = notes
        elif new_status == "Open":
            resolution_notes = None

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db = get_db()
        db.execute(
            """
            UPDATE tickets
            SET status=?, resolution_notes=?, rating=?, updated_at=?
            WHERE id=?
            """,
            (new_status, resolution_notes, rating, now, ticket_id),
        )
        action_label = (
            "Ticket Reopened"
            if new_status == "Open"
            else f"Marked {new_status}"
        )
        db.execute(
            """
            INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
            VALUES(?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                g.user["id"],
                action_label,
                current,
                new_status,
                notes or f"Status changed to {new_status}.",
                now,
            ),
        )
        db.commit()
        flash(f"Ticket status updated to {new_status}.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/tickets/<int:ticket_id>/comment", methods=("POST",))
    @login_required
    def ticket_comment(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        comment = request.form.get("comment", "").strip()
        if not comment:
            flash("Comment cannot be empty.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db = get_db()
        db.execute(
            """
            INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
            VALUES(?, ?, 'Comment Added', ?, ?, ?, ?)
            """,
            (ticket_id, g.user["id"], ticket["status"],
             ticket["status"], comment, now),
        )
        db.execute("UPDATE tickets SET updated_at = ? WHERE id = ?",
                   (now, ticket_id))
        db.commit()
        flash("Comment added.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/admin/users", methods=("GET",))
    @role_required("admin")
    def admin_users():
        db = get_db()
        users = db.execute(
            "SELECT id, name, email, role, department, created_at FROM users ORDER BY role, name"
        ).fetchall()
        return render_template("admin_users.html", users=users)

    @app.route("/analytics")
    @role_required("admin")
    def analytics():
        db = get_db()
        by_category = get_ticket_counts_by_category(db)
        by_status = get_ticket_counts_by_status(db)
        return render_template(
            "analytics.html",
            by_category=by_category,
            by_status=by_status,
            top_voted=get_top_voted_tickets(db, limit=5),
            tech_ratings=get_technician_ratings(db),
            total_tickets=sum(r["ticket_count"] for r in by_status),
            max_category_count=max([r["ticket_count"]
                                   for r in by_category] or [1]) or 1,
        )

    @app.route("/activity")
    @role_required("student")
    def activity():
        entries = get_student_activity(get_db(), g.user["id"], limit=50)
        return render_template("activity.html", entries=entries)

    @app.route("/help")
    @login_required
    def help_page():
        db = get_db()
        categories = db.execute(
            "SELECT name, sla_hours FROM categories ORDER BY name").fetchall()
        return render_template(
            "help.html",
            categories=categories,
            vote_threshold=HIGH_PRIORITY_VOTE_THRESHOLD,
        )

    @app.route("/api/tickets")
    def api_tickets():
        db = get_db()
        rows = db.execute(
            """
            SELECT t.ticket_code, t.title, t.location, t.priority, t.status,
                   c.name AS category, t.created_at, t.updated_at,
                   (SELECT COUNT(*) FROM ticket_votes v WHERE v.ticket_id=t.id) AS votes
            FROM tickets t
            JOIN categories c ON t.category_id=c.id
            ORDER BY t.id DESC
            """
        ).fetchall()
        tickets_list = [dict(r) for r in rows]
        status_counts = {}
        for item in tickets_list:
            st = item["status"]
            status_counts[st] = status_counts.get(st, 0) + 1
        return jsonify(
            {
                "total": len(tickets_list),
                "status_counts": status_counts,
                "tickets": tickets_list,
            }
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from db import (
    DEFAULT_DB_PATH,
    get_db_connection,
    get_student_activity,
    get_technician_ratings,
    get_ticket_counts_by_category,
    get_ticket_counts_by_status,
    get_top_voted_tickets,
    init_db,
)

VALID_PRIORITIES = ("Low", "Medium", "High")
VALID_ROLES = ("student", "admin", "technician")
HIGH_PRIORITY_VOTE_THRESHOLD = 3
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@bmsit\.in$")


def is_allowed_image(filename: str) -> bool:
    """Return True if filename has an allowed image extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def is_valid_email(email: str) -> bool:
    """Validate BMSIT college email format (@bmsit.in)."""
    return bool(EMAIL_REGEX.match(email))


def validate_password(password: str):
    """Return an error message if password does not meet strength rules, else None."""
    if len(password) < 8:
        return "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return "Password must include at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return "Password must include at least one lowercase letter."
    if not re.search(r"\d", password):
        return "Password must include at least one number."
    return None


def create_app(test_config=None):
    """Application factory for the Campus Issue & Maintenance Ticketing System."""
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get(
            "SECRET_KEY", "dev-campus-ticketing-secret-key"),
        DATABASE=DEFAULT_DB_PATH,
        UPLOAD_FOLDER=os.path.join(
            os.path.dirname(__file__), "static", "uploads"),
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    init_db(app.config["DATABASE"], seed=True)

    def get_db():
        if "db" not in g:
            g.db = get_db_connection(app.config["DATABASE"])
        return g.db

    @app.teardown_appcontext
    def close_db(exception=None):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.before_request
    def load_logged_in_user():
        user_id = session.get("user_id")
        if user_id is None:
            g.user = None
        else:
            g.user = (
                get_db()
                .execute(
                    "SELECT id, name, email, role, department FROM users WHERE id = ?",
                    (user_id,),
                )
                .fetchone()
            )

    def login_required(view):
        @wraps(view)
        def wrapped_view(**kwargs):
            if g.user is None:
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("login"))
            return view(**kwargs)

        return wrapped_view

    def role_required(*roles):
        def decorator(view):
            @wraps(view)
            def wrapped_view(**kwargs):
                if g.user is None:
                    flash("Please sign in to continue.", "warning")
                    return redirect(url_for("login"))
                if g.user["role"] not in roles:
                    abort(403)
                return view(**kwargs)

            return wrapped_view

        return decorator

    @app.route("/")
    def index():
        if g.user:
            return redirect(url_for("dashboard"))
        return redirect(url_for("login"))

    @app.route("/login", methods=("GET", "POST"))
    def login():
        if g.user:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            db = get_db()
            user = db.execute(
                "SELECT * FROM users WHERE lower(email) = ?", (email,)
            ).fetchone()

            if user is None or not check_password_hash(user["password_hash"], password):
                flash("Invalid email or password.", "danger")
            else:
                session.clear()
                session["user_id"] = user["id"]
                flash(f"Welcome back, {user['name']}!", "success")
                return redirect(url_for("dashboard"))
        return render_template("login.html")

    @app.route("/register", methods=("GET", "POST"))
    def register():
        if g.user:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            department = request.form.get(
                "department", "").strip() or "General"
            password = request.form.get("password", "")

            if not name or not is_valid_email(email):
                flash(
                    "Please enter your full name and a valid @bmsit.in college email address.", "danger")
            elif (pw_error := validate_password(password)) is not None:
                flash(pw_error, "danger")
            else:
                db = get_db()
                existing = db.execute(
                    "SELECT id FROM users WHERE lower(email) = ?", (email,)
                ).fetchone()
                if existing:
                    flash("An account with this email already exists.", "danger")
                else:
                    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    db.execute(
                        """
                        INSERT INTO users (name, email, password_hash, role, department, created_at)
                        VALUES (?, ?, ?, 'student', ?, ?)
                        """,
                        (name, email, generate_password_hash(
                            password), department, now),
                    )
                    db.commit()
                    flash("Registration successful! Please sign in.", "success")
                    return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been signed out.", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required
    def dashboard():
        db = get_db()
        status_filter = request.args.get("status", "").strip()
        priority_filter = request.args.get("priority", "").strip()
        category_filter = request.args.get("category", "").strip()
        search_q = request.args.get("q", "").strip()
        tab = request.args.get("tab", "all").strip()

        base_query = """
            SELECT t.*, c.name AS category_name,
                   r.name AS reporter_name,
                   a.name AS assignee_name,
                   (SELECT COUNT(*) FROM ticket_votes v WHERE v.ticket_id = t.id) AS vote_count,
                   EXISTS(SELECT 1 FROM ticket_votes v WHERE v.ticket_id = t.id AND v.user_id = ?) AS user_voted
            FROM tickets t
            JOIN categories c ON t.category_id = c.id
            JOIN users r ON t.reporter_id = r.id
            LEFT JOIN users a ON t.assignee_id = a.id
        """
        conditions = []
        params = [g.user["id"]]

        if g.user["role"] == "technician":
            conditions.append("t.assignee_id = ?")
            params.append(g.user["id"])
        elif g.user["role"] == "student":
            if tab == "mine":
                conditions.append("t.reporter_id = ?")
                params.append(g.user["id"])
            elif tab == "voted":
                conditions.append(
                    "EXISTS(SELECT 1 FROM ticket_votes v WHERE v.ticket_id = t.id AND v.user_id = ?)"
                )
                params.append(g.user["id"])

        if status_filter:
            conditions.append("t.status = ?")
            params.append(status_filter)
        if priority_filter:
            conditions.append("t.priority = ?")
            params.append(priority_filter)
        if category_filter:
            conditions.append("t.category_id = ?")
            params.append(int(category_filter))
        if search_q:
            conditions.append(
                "(t.title LIKE ? OR t.ticket_code LIKE ? OR t.location LIKE ?)")
            like_q = f"%{search_q}%"
            params.extend([like_q, like_q, like_q])

        where_clause = (" WHERE " + " AND ".join(conditions)
                        ) if conditions else ""
        tickets = db.execute(
            base_query + where_clause + " ORDER BY t.updated_at DESC", params
        ).fetchall()

        # Role-scoped summary metrics
        scope_cond = ""
        scope_params = []
        if g.user["role"] == "technician":
            scope_cond = "WHERE assignee_id = ?"
            scope_params = [g.user["id"]]

        all_scoped = db.execute(
            f"SELECT status, due_date FROM tickets {scope_cond}", scope_params
        ).fetchall()
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        today_str = datetime.now().strftime("%Y-%m-%d")
        stats = {
            "total": len(all_scoped),
            "open": sum(1 for t in all_scoped if t["status"] in ("Open", "Assigned")),
            "in_progress": sum(1 for t in all_scoped if t["status"] == "In Progress"),
            "resolved": sum(1 for t in all_scoped if t["status"] in ("Resolved", "Closed")),
            "overdue": sum(
                1
                for t in all_scoped
                if t["due_date"]
                and t["due_date"] < now_str
                and t["status"] not in ("Resolved", "Closed")
            ),
        }

        categories = db.execute(
            "SELECT id, name FROM categories ORDER BY name").fetchall()
        technicians = db.execute(
            "SELECT id, name, department FROM users WHERE role = 'technician' ORDER BY name"
        ).fetchall()

        return render_template(
            "dashboard.html",
            tickets=tickets,
            stats=stats,
            categories=categories,
            technicians=technicians,
            today_str=today_str,
            now_str=now_str,
            tab=tab,
            filters={
                "status": status_filter,
                "priority": priority_filter,
                "category": category_filter,
                "q": search_q,
            },
        )

    @app.route("/admin/tickets/export")
    @login_required
    @role_required("admin")
    def export_tickets():
        db = get_db()

        status_filter = request.args.get("status", "").strip()
        priority_filter = request.args.get("priority", "").strip()
        category_filter = request.args.get("category", "").strip()
        search_q = request.args.get("q", "").strip()

        query = """
            SELECT t.ticket_code, t.title, t.description, t.location,
                   t.priority, t.status, c.name AS category_name,
                   r.name AS reporter_name, a.name AS assignee_name,
                   t.due_date, t.created_at, t.updated_at
            FROM tickets t
            JOIN categories c ON t.category_id = c.id
            JOIN users r ON t.reporter_id = r.id
            LEFT JOIN users a ON t.assignee_id = a.id
        """

        conditions = []
        params = []

        if status_filter:
            conditions.append("t.status = ?")
            params.append(status_filter)

        if priority_filter:
            conditions.append("t.priority = ?")
            params.append(priority_filter)

        if category_filter:
            conditions.append("t.category_id = ?")
            params.append(int(category_filter))

        if search_q:
            conditions.append(
                "(t.title LIKE ? OR t.ticket_code LIKE ? OR t.location LIKE ?)"
            )
            like_q = f"%{search_q}%"
            params.extend([like_q, like_q, like_q])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY t.updated_at DESC"

        tickets = db.execute(query, params).fetchall()

        output = io.StringIO()
        writer = csv.writer(output)

        writer.writerow([
            "Ticket Code", "Title", "Description", "Location",
            "Priority", "Status", "Category", "Reporter",
            "Assignee", "Due Date", "Created At", "Updated At"
        ])

        for ticket in tickets:
            writer.writerow([
                ticket["ticket_code"], ticket["title"],
                ticket["description"], ticket["location"],
                ticket["priority"], ticket["status"],
                ticket["category_name"], ticket["reporter_name"],
                ticket["assignee_name"], ticket["due_date"],
                ticket["created_at"], ticket["updated_at"]
            ])

        response = make_response(output.getvalue())
        response.headers["Content-Disposition"] = (
            "attachment; filename=campus_tickets.csv"
        )
        response.headers["Content-Type"] = "text/csv; charset=utf-8"

        return response

    @app.route("/tickets/new", methods=("GET", "POST"))
    @role_required("student", "admin")
    def ticket_new():
        db = get_db()
        categories = db.execute(
            "SELECT id, name, sla_hours FROM categories ORDER BY name").fetchall()

        if request.method == "POST":
            title = request.form.get("title", "").strip()
            description = request.form.get("description", "").strip()
            location = request.form.get("location", "").strip()
            priority = request.form.get("priority", "Medium")
            category_id = request.form.get("category_id", "")

            if not title or not description or not location or priority not in VALID_PRIORITIES or not category_id:
                flash("Please fill in all required fields.", "danger")
            else:
                duplicate = db.execute(
                    """
                    SELECT id, ticket_code, title, status
                    FROM tickets
                    WHERE category_id = ?
                      AND LOWER(TRIM(location)) = LOWER(TRIM(?))
                      AND status IN ('Open', 'Assigned', 'In Progress')
                    LIMIT 1
                    """,
                    (int(category_id), location),
                ).fetchone()

                if duplicate:
                    flash(
                        f"Similar issue already exists: {duplicate['ticket_code']} "
                        f"({duplicate['title']}). Please check the existing ticket "
                        "before submitting another.",
                        "warning",
                    )
                    return render_template("ticket_new.html", categories=categories)

                photo = request.files.get("photo")
                image_filename = None
                photo = request.files.get("photo")
                image_filename = None
                if photo and photo.filename:
                    if not is_allowed_image(photo.filename):
                        flash(
                            "Only PNG, JPG, JPEG, or WEBP images are allowed.", "danger")
                        return render_template("ticket_new.html", categories=categories)
                    safe_name = secure_filename(photo.filename)
                    image_filename = f"{uuid.uuid4().hex[:8]}_{safe_name}"
                    photo.save(os.path.join(
                        app.config["UPLOAD_FOLDER"], image_filename))

                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                next_num = (
                    db.execute(
                        "SELECT COALESCE(MAX(id), 0) + 1001 FROM tickets").fetchone()[0]
                )
                ticket_code = f"CMP-{next_num}"
                sla_hours = db.execute(
                    "SELECT sla_hours FROM categories WHERE id = ?",
                    (int(category_id),)
                ).fetchone()["sla_hours"]

                due_date = (
                    datetime.now() + timedelta(hours=sla_hours)
                ).strftime("%Y-%m-%d %H:%M:%S")

                cur = db.execute(
                    """
                    INSERT INTO tickets (
                        ticket_code, title, description, location, priority,
                        status, category_id, reporter_id, image_filename,
                        due_date, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, 'Open', ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        ticket_code,
                        title,
                        description,
                        location,
                        priority,
                        int(category_id),
                        g.user["id"],
                        image_filename,
                        due_date,
                        now,
                        now,
                    ),

                )
                ticket_id = cur.lastrowid
                db.execute(
                    """
                    INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
                    VALUES(?, ?, 'Ticket Created', NULL, 'Open', 'Issue submitted.', ?)
                    """,
                    (ticket_id, g.user["id"], now),
                )
                db.commit()
                flash(f"Ticket {ticket_code} created successfully!", "success")
                return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        return render_template("ticket_new.html", categories=categories)

    def _get_authorized_ticket(ticket_id: int):
        db = get_db()
        ticket = db.execute(
            """
            SELECT t.*, c.name AS category_name, c.sla_hours,
                   r.name AS reporter_name, r.email AS reporter_email,
                   a.name AS assignee_name
            FROM tickets t
            JOIN categories c ON t.category_id=c.id
            JOIN users r ON t.reporter_id=r.id
            LEFT JOIN users a ON t.assignee_id=a.id
            WHERE t.id=?
            """,
            (ticket_id,),
        ).fetchone()
        if ticket is None:
            abort(404)
        if g.user["role"] == "technician" and ticket["assignee_id"] != g.user["id"]:
            abort(403)
        return ticket

    @app.route("/tickets/<int:ticket_id>")
    @login_required
    def ticket_detail(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        db = get_db()
        logs = db.execute(
            """
            SELECT l.*, u.name AS actor_name, u.role AS actor_role
            FROM ticket_logs l
            JOIN users u ON l.actor_id=u.id
            WHERE l.ticket_id=?
            ORDER BY l.created_at ASC, l.id ASC
            """,
            (ticket_id,),
        ).fetchall()
        vote_count = db.execute(
            "SELECT COUNT(*) FROM ticket_votes WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()[0]
        user_voted = bool(
            db.execute(
                "SELECT 1 FROM ticket_votes WHERE ticket_id = ? AND user_id = ?",
                (ticket_id, g.user["id"]),
            ).fetchone()
        )
        technicians = db.execute(
            """
    SELECT u.id, u.name, u.department,
           COUNT(t.id) AS workload
    FROM users u
    LEFT JOIN tickets t
        ON t.assignee_id = u.id
        AND t.status IN ('Assigned', 'In Progress')
    WHERE u.role = 'technician'
    GROUP BY u.id, u.name, u.department
    ORDER BY u.name
    """
        ).fetchall()
        return render_template(
            "ticket_detail.html",
            ticket=ticket,
            logs=logs,
            technicians=technicians,
            vote_count=vote_count,
            user_voted=user_voted,
            vote_threshold=HIGH_PRIORITY_VOTE_THRESHOLD,
        )

    @app.route("/tickets/<int:ticket_id>/vote", methods=("POST",))
    @role_required("student")
    def ticket_vote(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        if ticket["status"] == "Closed":
            flash("Closed tickets cannot be voted on.", "warning")
            return redirect(request.referrer or url_for("ticket_detail", ticket_id=ticket_id))

        db = get_db()
        existing = db.execute(
            "SELECT 1 FROM ticket_votes WHERE ticket_id = ? AND user_id = ?",
            (ticket_id, g.user["id"]),
        ).fetchone()
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if existing:
            db.execute(
                "DELETE FROM ticket_votes WHERE ticket_id = ? AND user_id = ?",
                (ticket_id, g.user["id"]),
            )
            db.commit()
            flash("Your vote was removed.", "info")
        else:
            db.execute(
                "INSERT INTO ticket_votes (ticket_id, user_id, created_at) VALUES (?, ?, ?)",
                (ticket_id, g.user["id"], now),
            )
            vote_count = db.execute(
                "SELECT COUNT(*) FROM ticket_votes WHERE ticket_id = ?", (ticket_id,)
            ).fetchone()[0]
            if vote_count >= HIGH_PRIORITY_VOTE_THRESHOLD and ticket["priority"] != "High":
                db.execute(
                    "UPDATE tickets SET priority = 'High', updated_at = ? WHERE id = ?",
                    (now, ticket_id),
                )
                db.execute(
                    """
                    INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
                    VALUES(?, ?, 'Priority Escalated', ?, ?, ?, ?)
                    """,
                    (
                        ticket_id,
                        g.user["id"],
                        ticket["status"],
                        ticket["status"],
                        f"Automatically escalated to High priority after reaching {vote_count} student votes.",
                        now,
                    ),
                )
                flash(
                    f"Vote recorded! Ticket reached {vote_count} votes and was escalated to High priority.",
                    "success",
                )
            else:
                flash(
                    f"Vote recorded! ({vote_count}/{HIGH_PRIORITY_VOTE_THRESHOLD} votes for High priority)",
                    "success",
                )
            db.commit()

        return redirect(request.referrer or url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/tickets/<int:ticket_id>/assign", methods=("POST",))
    @role_required("admin")
    def ticket_assign(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        assignee_id = request.form.get("assignee_id", "").strip()
        due_date = request.form.get("due_date", "").strip() or None

        if not assignee_id:
            flash("Please select a technician.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        db = get_db()
        tech = db.execute(
            "SELECT id, name FROM users WHERE id = ? AND role = 'technician'",
            (int(assignee_id),),
        ).fetchone()
        if tech is None:
            flash("Selected technician not found.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        new_status = "Assigned" if ticket["status"] == "Open" else ticket["status"]
        db.execute(
            """
            UPDATE tickets
            SET assignee_id=?, due_date=?, status=?, updated_at=?
            WHERE id=?
            """,
            (tech["id"], due_date, new_status, now, ticket_id),
        )
        db.execute(
            """
            INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
            VALUES(?, ?, 'Ticket Assigned', ?, ?, ?, ?)
            """,
            (
                ticket_id,
                g.user["id"],
                ticket["status"],
                new_status,
                f"Assigned to {tech['name']}" +
                (f" (Due: {due_date})" if due_date else ""),
                now,
            ),
        )
        db.commit()
        flash(f"Ticket assigned to {tech['name']}.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/tickets/<int:ticket_id>/status", methods=("POST",))
    @role_required("admin", "technician")
    def ticket_status(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        new_status = request.form.get("new_status", "").strip()
        notes = request.form.get("notes", "").strip()
        rating_raw = request.form.get("rating", "").strip()

        role = g.user["role"]
        current = ticket["status"]

        allowed = {
            "technician": {
                "Assigned": ["In Progress", "Resolved"],
                "In Progress": ["Resolved"],
            },
            "admin": {
                "Open": ["In Progress", "Resolved", "Closed"],
                "Assigned": ["In Progress", "Resolved", "Closed"],
                "In Progress": ["Resolved", "Closed"],
                "Resolved": ["Closed", "Open"],
            },
        }

        if new_status not in allowed.get(role, {}).get(current, []):
            flash(
                f"Transition from {current} to {new_status} is not allowed for your role.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        rating = ticket["rating"]
        if rating_raw and new_status == "Closed":
            try:
                r_val = int(rating_raw)
                if 1 <= r_val <= 5:
                    rating = r_val
            except ValueError:
                pass

        resolution_notes = ticket["resolution_notes"]
        if new_status == "Resolved" and notes:
            resolution_notes = notes
        elif new_status == "Open":
            resolution_notes = None

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db = get_db()
        db.execute(
            """
            UPDATE tickets
            SET status=?, resolution_notes=?, rating=?, updated_at=?
            WHERE id=?
            """,
            (new_status, resolution_notes, rating, now, ticket_id),
        )
        action_label = (
            "Ticket Reopened"
            if new_status == "Open"
            else f"Marked {new_status}"
        )
        db.execute(
            """
            INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
            VALUES(?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket_id,
                g.user["id"],
                action_label,
                current,
                new_status,
                notes or f"Status changed to {new_status}.",
                now,
            ),
        )
        db.commit()
        flash(f"Ticket status updated to {new_status}.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/tickets/<int:ticket_id>/comment", methods=("POST",))
    @login_required
    def ticket_comment(ticket_id):
        ticket = _get_authorized_ticket(ticket_id)
        comment = request.form.get("comment", "").strip()
        if not comment:
            flash("Comment cannot be empty.", "danger")
            return redirect(url_for("ticket_detail", ticket_id=ticket_id))

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        db = get_db()
        db.execute(
            """
            INSERT INTO ticket_logs(ticket_id, actor_id, action, old_status, new_status, comment, created_at)
            VALUES(?, ?, 'Comment Added', ?, ?, ?, ?)
            """,
            (ticket_id, g.user["id"], ticket["status"],
             ticket["status"], comment, now),
        )
        db.execute("UPDATE tickets SET updated_at = ? WHERE id = ?",
                   (now, ticket_id))
        db.commit()
        flash("Comment added.", "success")
        return redirect(url_for("ticket_detail", ticket_id=ticket_id))

    @app.route("/admin/users", methods=("GET",))
    @role_required("admin")
    def admin_users():
        db = get_db()
        users = db.execute(
            "SELECT id, name, email, role, department, created_at FROM users ORDER BY role, name"
        ).fetchall()
        return render_template("admin_users.html", users=users)

    @app.route("/analytics")
    @role_required("admin")
    def analytics():
        db = get_db()
        by_category = get_ticket_counts_by_category(db)
        by_status = get_ticket_counts_by_status(db)
        return render_template(
            "analytics.html",
            by_category=by_category,
            by_status=by_status,
            top_voted=get_top_voted_tickets(db, limit=5),
            tech_ratings=get_technician_ratings(db),
            total_tickets=sum(r["ticket_count"] for r in by_status),
            max_category_count=max([r["ticket_count"]
                                   for r in by_category] or [1]) or 1,
        )

    @app.route("/activity")
    @role_required("student")
    def activity():
        entries = get_student_activity(get_db(), g.user["id"], limit=50)
        return render_template("activity.html", entries=entries)

    @app.route("/help")
    @login_required
    def help_page():
        db = get_db()
        categories = db.execute(
            "SELECT name, sla_hours FROM categories ORDER BY name").fetchall()
        return render_template(
            "help.html",
            categories=categories,
            vote_threshold=HIGH_PRIORITY_VOTE_THRESHOLD,
        )

    @app.route("/api/tickets")
    def api_tickets():
        db = get_db()
        rows = db.execute(
            """
            SELECT t.ticket_code, t.title, t.location, t.priority, t.status,
                   c.name AS category, t.created_at, t.updated_at,
                   (SELECT COUNT(*) FROM ticket_votes v WHERE v.ticket_id=t.id) AS votes
            FROM tickets t
            JOIN categories c ON t.category_id=c.id
            ORDER BY t.id DESC
            """
        ).fetchall()
        tickets_list = [dict(r) for r in rows]
        status_counts = {}
        for item in tickets_list:
            st = item["status"]
            status_counts[st] = status_counts.get(st, 0) + 1
        return jsonify(
            {
                "total": len(tickets_list),
                "status_counts": status_counts,
                "tickets": tickets_list,
            }
        )

    return app


if __name__ == "__main__":
    app = create_app()
    app.run(debug=True, port=5000)
