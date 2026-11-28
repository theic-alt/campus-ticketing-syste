import os
import sqlite3
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "campus_tickets.db")

DEFAULT_CATEGORIES = [
    ("IT & Network", 24),
    ("Electrical", 24),
    ("Plumbing", 48),
    ("Classroom & Furniture", 72),
    ("Hostel & Housekeeping", 48),
    ("Parking & Vehicles", 24),
    ("Faculty / Teacher Report", 72),
    ("Labs & Equipment", 48),
    ("Library & Study Rooms", 48),
    ("Canteen & Mess / Food", 24),
    ("Drinking Water & Coolers", 12),
    ("Washrooms & Sanitation", 12),
    ("Security & Safety", 6),
    ("Medical & First Aid", 4),
    ("College Bus & Transport", 24),
    ("Sports & Gym Facilities", 72),
    ("Elevator & Accessibility", 12),
    ("Campus Wi-Fi & Biometrics", 24),
    ("Academics & Exam Cell", 72),
    ("Other / General", 72),
]


def get_db_connection(db_path: str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a SQLite connection with row_factory and foreign keys enabled."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str = DEFAULT_DB_PATH, seed: bool = True) -> None:
    """Create database tables and optionally seed initial demo data."""
    conn = get_db_connection(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'admin', 'technician')),
            department TEXT NOT NULL DEFAULT 'General',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            sla_hours INTEGER NOT NULL DEFAULT 48
        );

        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_code TEXT NOT NULL UNIQUE,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            location TEXT NOT NULL,
            priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High')),
            status TEXT NOT NULL CHECK(status IN ('Open', 'Assigned', 'In Progress', 'Resolved', 'Closed')),
            category_id INTEGER NOT NULL,
            reporter_id INTEGER NOT NULL,
            assignee_id INTEGER,
            due_date TEXT,
            resolution_notes TEXT,
            rating INTEGER CHECK(rating IS NULL OR (rating BETWEEN 1 AND 5)),
            image_filename TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id),
            FOREIGN KEY (reporter_id) REFERENCES users(id),
            FOREIGN KEY (assignee_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS ticket_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_id INTEGER NOT NULL,
            actor_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            old_status TEXT,
            new_status TEXT,
            comment TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
            FOREIGN KEY (actor_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS ticket_votes (
            ticket_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            PRIMARY KEY (ticket_id, user_id),
            FOREIGN KEY (ticket_id) REFERENCES tickets(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """
    )

    # Safe migration for existing databases
    cols = [r[1] for r in cur.execute("PRAGMA table_info(tickets)").fetchall()]
    if "image_filename" not in cols:
        cur.execute("ALTER TABLE tickets ADD COLUMN image_filename TEXT")

    if seed:
        cur.executemany(
            "INSERT OR IGNORE INTO categories (name, sla_hours) VALUES (?, ?)",
            DEFAULT_CATEGORIES,
        )
        existing_users = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing_users == 0:
            _seed_data(cur)

    conn.commit()
    conn.close()


def _seed_data(cur: sqlite3.Cursor) -> None:
    """Insert demo users and sample tickets."""
    now = datetime.now()
    fmt = "%Y-%m-%d %H:%M:%S"

    users = [
        (
            "Dr. Ananya Sharma",
            "admin@bmsit.in",
            generate_password_hash("admin123"),
            "admin",
            "Estate & Maintenance Office",
            now.strftime(fmt),
        ),
        (
            "Rajesh Kumar",
            "tech1@bmsit.in",
            generate_password_hash("tech123"),
            "technician",
            "IT & Network",
            now.strftime(fmt),
        ),
        (
            "Vikram Patel",
            "tech2@bmsit.in",
            generate_password_hash("tech123"),
            "technician",
            "Electrical & Plumbing",
            now.strftime(fmt),
        ),
        (
            "Aarav Mehta",
            "student@bmsit.in",
            generate_password_hash("student123"),
            "student",
            "Computer Science (5th Sem)",
            now.strftime(fmt),
        ),
    ]
    cur.executemany(
        """
        INSERT INTO users (name, email, password_hash, role, department, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        users,
    )

    sample_tickets = [
        (
            "CMP-1001",
            "Lab 3 Wi-Fi Access Point Not Responding",
            "Students in CS Lab 3 cannot connect to CampusNet since 9:00 AM. Router LED is blinking red.",
            "Academic Block B - Lab 3",
            "High",
            "In Progress",
            1,
            4,
            2,
            (now + timedelta(days=1)).strftime("%Y-%m-%d"),
            None,
            None,
            (now - timedelta(hours=5)).strftime(fmt),
            (now - timedelta(hours=2)).strftime(fmt),
        ),
        (
            "CMP-1002",
            "Projector Flickering in Room 204",
            "HDMI port on the ceiling projector drops signal every few minutes during lectures.",
            "Academic Block A - Room 204",
            "Medium",
            "Assigned",
            1,
            4,
            2,
            (now + timedelta(days=2)).strftime("%Y-%m-%d"),
            None,
            None,
            (now - timedelta(days=1)).strftime(fmt),
            (now - timedelta(hours=12)).strftime(fmt),
        ),
        (
            "CMP-1003",
            "Ceiling Fan Regulator Sparking",
            "Regulator switch near the back row emits sparks when turned to speed 3.",
            "Academic Block C - Room 108",
            "High",
            "Open",
            2,
            4,
            None,
            None,
            None,
            None,
            (now - timedelta(hours=1)).strftime(fmt),
            (now - timedelta(hours=1)).strftime(fmt),
        ),
        (
            "CMP-1004",
            "Water Cooler Tap Leaking",
            "Continuous drip from the cold water tap on the 2nd floor corridor.",
            "Hostel Block 1 - 2nd Floor",
            "Low",
            "Resolved",
            3,
            4,
            3,
            (now + timedelta(days=1)).strftime("%Y-%m-%d"),
            "Replaced worn-out washer and tested pressure.",
            None,
            (now - timedelta(days=2)).strftime(fmt),
            (now - timedelta(hours=4)).strftime(fmt),
        ),
    ]
    cur.executemany(
        """
        INSERT INTO tickets (
            ticket_code, title, description, location, priority, status,
            category_id, reporter_id, assignee_id, due_date, resolution_notes,
            rating, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        sample_tickets,
    )

    sample_logs = [
        (1, 4, "Ticket Created", None, "Open", "Initial report submitted.", (now - timedelta(hours=5)).strftime(fmt)),
        (1, 1, "Ticket Assigned", "Open", "Assigned", "Assigned to Rajesh Kumar (IT).", (now - timedelta(hours=4)).strftime(fmt)),
        (1, 2, "Status Updated", "Assigned", "In Progress", "Inspecting switch port in server rack.", (now - timedelta(hours=2)).strftime(fmt)),
        (2, 4, "Ticket Created", None, "Open", "Initial report submitted.", (now - timedelta(days=1)).strftime(fmt)),
        (2, 1, "Ticket Assigned", "Open", "Assigned", "Assigned to Rajesh Kumar.", (now - timedelta(hours=12)).strftime(fmt)),
        (3, 4, "Ticket Created", None, "Open", "Initial report submitted.", (now - timedelta(hours=1)).strftime(fmt)),
        (4, 4, "Ticket Created", None, "Open", "Initial report submitted.", (now - timedelta(days=2)).strftime(fmt)),
        (4, 1, "Ticket Assigned", "Open", "Assigned", "Assigned to Vikram Patel.", (now - timedelta(days=1)).strftime(fmt)),
        (4, 3, "Ticket Resolved", "Assigned", "Resolved", "Replaced worn-out washer and tested pressure.", (now - timedelta(hours=4)).strftime(fmt)),
    ]
    cur.executemany(
        """
        INSERT INTO ticket_logs (ticket_id, actor_id, action, old_status, new_status, comment, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        sample_logs,
    )


# ---------------------------------------------------------------------------
# Analytics & activity queries
# ---------------------------------------------------------------------------
TICKET_STATUSES = ("Open", "Assigned", "In Progress", "Resolved", "Closed")


def get_ticket_counts_by_category(conn: sqlite3.Connection) -> list:
    """Ticket count per category (including categories with zero tickets)."""
    return conn.execute(
        """
        SELECT c.name AS category, COUNT(t.id) AS ticket_count
        FROM categories c
        LEFT JOIN tickets t ON t.category_id = c.id
        GROUP BY c.id
        ORDER BY ticket_count DESC, c.name ASC
        """
    ).fetchall()


def get_ticket_counts_by_status(conn: sqlite3.Connection) -> list:
    """Ticket count per status, in workflow order, including zero counts."""
    rows = conn.execute(
        "SELECT status, COUNT(*) AS ticket_count FROM tickets GROUP BY status"
    ).fetchall()
    counts = {r["status"]: r["ticket_count"] for r in rows}
    return [{"status": s, "ticket_count": counts.get(s, 0)} for s in TICKET_STATUSES]


def get_top_voted_tickets(conn: sqlite3.Connection, limit: int = 5) -> list:
    """Tickets with at least one vote, ordered by vote count (highest first)."""
    return conn.execute(
        """
        SELECT t.id, t.ticket_code, t.title, t.status, t.priority,
               c.name AS category_name,
               COUNT(v.user_id) AS vote_count
        FROM tickets t
        JOIN categories c ON t.category_id = c.id
        JOIN ticket_votes v ON v.ticket_id = t.id
        GROUP BY t.id
        ORDER BY vote_count DESC, t.updated_at DESC, t.id ASC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def get_technician_ratings(conn: sqlite3.Connection) -> list:
    """Average star rating (and rated-ticket count) per technician.

    Only Closed tickets that actually carry a rating are counted.
    Technicians with no rated closed tickets are listed with avg_rating = NULL.
    """
    return conn.execute(
        """
        SELECT u.id, u.name, u.department,
               ROUND(AVG(t.rating), 2) AS avg_rating,
               COUNT(t.id) AS rated_count
        FROM users u
        LEFT JOIN tickets t
               ON t.assignee_id = u.id
              AND t.status = 'Closed'
              AND t.rating IS NOT NULL
        WHERE u.role = 'technician'
        GROUP BY u.id
        ORDER BY (avg_rating IS NULL), avg_rating DESC, u.name ASC
        """
    ).fetchall()


def get_student_activity(conn: sqlite3.Connection, user_id: int, limit: int = 50) -> list:
    """Most recent ticket_logs for tickets the user reported or voted on."""
    return conn.execute(
        """
        SELECT l.id, l.action, l.old_status, l.new_status, l.comment, l.created_at,
               t.id AS ticket_id, t.ticket_code, t.title,
               u.name AS actor_name, u.role AS actor_role,
               (t.reporter_id = ?) AS is_reporter
        FROM ticket_logs l
        JOIN tickets t ON l.ticket_id = t.id
        JOIN users u ON l.actor_id = u.id
        WHERE t.reporter_id = ?
           OR EXISTS (SELECT 1 FROM ticket_votes v
                      WHERE v.ticket_id = t.id AND v.user_id = ?)
        ORDER BY l.created_at DESC, l.id DESC
        LIMIT ?
        """,
        (user_id, user_id, user_id, limit),
    ).fetchall()
