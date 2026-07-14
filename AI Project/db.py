import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "attendance.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist and seed existing students."""
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id   INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            registered_at TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            student_name TEXT NOT NULL,
            time         TEXT NOT NULL,
            date         TEXT NOT NULL,
            day_of_week  TEXT NOT NULL,
            hour         INTEGER NOT NULL
        )
    """)

    # Pre-seed the two existing students
    existing = [
        "Abhishek Joy Blesson",
        "Abel George Varghese",
    ]
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    for name in existing:
        c.execute(
            "INSERT OR IGNORE INTO students (name, registered_at) VALUES (?, ?)",
            (name, now_str),
        )

    conn.commit()
    conn.close()


def add_student(name: str) -> bool:
    """Register a new student. Returns True if added, False if already exists."""
    conn = get_connection()
    c = conn.cursor()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        c.execute(
            "INSERT INTO students (name, registered_at) VALUES (?, ?)",
            (name, now_str),
        )
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def get_all_students():
    """Return list of all student names."""
    conn = get_connection()
    rows = conn.execute("SELECT name FROM students ORDER BY id").fetchall()
    conn.close()
    return [r["name"] for r in rows]


def log_attendance(name: str):
    """Log attendance entry (up to 3 periods per day, skipping weekends)."""
    now = datetime.now()
    if now.weekday() >= 5:  # Skip Saturday (5) and Sunday (6)
        return False

    date_str = now.strftime("%d-%m-%Y")
    time_str = now.strftime("%H:%M:%S")
    day_of_week = now.strftime("%A")
    hour = now.hour

    conn = get_connection()
    c = conn.cursor()

    # Get today's logs for the student
    logs_today = c.execute(
        "SELECT hour FROM attendance WHERE student_name=? AND date=?",
        (name, date_str),
    ).fetchall()

    # Limit to 3 periods per day
    if len(logs_today) >= 3:
        conn.close()
        return False

    # Prevent duplicate logging within the same hour
    for log in logs_today:
        if log["hour"] == hour:
            conn.close()
            return False

    c.execute(
        "INSERT INTO attendance (student_name, time, date, day_of_week, hour) VALUES (?,?,?,?,?)",
        (name, time_str, date_str, day_of_week, hour),
    )
    conn.commit()
    conn.close()
    return True


def get_all_attendance(name_filter: str = "", date_filter: str = ""):
    """Return attendance records with optional filters."""
    conn = get_connection()
    query = "SELECT * FROM attendance WHERE 1=1"
    params = []
    if name_filter:
        query += " AND student_name LIKE ?"
        params.append(f"%{name_filter}%")
    if date_filter:
        query += " AND date=?"
        params.append(date_filter)
    query += " ORDER BY date DESC, time DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_attendance_dataframe():
    """Return all attendance as a pandas DataFrame for ML."""
    import pandas as pd
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM attendance", conn)
    conn.close()
    return df


def import_from_csv(csv_path: str):
    """Import existing attendance.csv into the SQLite database (deduplicates)."""
    import csv
    if not os.path.exists(csv_path):
        return 0
    conn = get_connection()
    c = conn.cursor()
    count = 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        for row in reader:
            if len(row) < 3:
                continue
            name, time_str, date_str = row[0].strip(), row[1].strip(), row[2].strip()
            if not name or name == "Name":
                continue
            # Parse day_of_week and hour from existing data
            try:
                dt = datetime.strptime(f"{date_str} {time_str}", "%d-%m-%Y %H:%M:%S")
                day_of_week = dt.strftime("%A")
                hour = dt.hour
            except ValueError:
                day_of_week = "Unknown"
                hour = 0

            existing = c.execute(
                "SELECT id FROM attendance WHERE student_name=? AND date=? AND time=?",
                (name, date_str, time_str),
            ).fetchone()
            if not existing:
                c.execute(
                    "INSERT INTO attendance (student_name, time, date, day_of_week, hour) VALUES (?,?,?,?,?)",
                    (name, time_str, date_str, day_of_week, hour),
                )
                count += 1
    conn.commit()
    conn.close()
    return count


def seed_synthetic_data():
    """Seed 60 days of synthetic attendance data for both students so analytics are populated."""
    import random
    from datetime import timedelta

    conn = get_connection()
    c = conn.cursor()

    students = ["Abhishek Joy Blesson", "Abel George Varghese"]
    base_date = datetime(2026, 1, 1)

    for i in range(90):
        current_date = base_date + timedelta(days=i)
        # Skip Saturdays (5) and Sundays (6)
        if current_date.weekday() >= 5:
            continue
        date_str = current_date.strftime("%d-%m-%Y")
        day_of_week = current_date.strftime("%A")

        for name in students:
            # 80% attendance probability for the day
            if random.random() > 0.80:
                continue
            
            # Generate 3 distinct periods for the day
            periods = [
                random.randint(8, 10),    # Morning
                random.randint(11, 13),   # Mid-day
                random.randint(14, 16)    # Afternoon
            ]

            for hour in periods:
                # 90% chance to attend a specific period if they attended the day
                if random.random() > 0.90:
                    continue

                minute = random.randint(0, 59)
                second = random.randint(0, 59)
                time_str = f"{hour:02d}:{minute:02d}:{second:02d}"

                existing = c.execute(
                    "SELECT id FROM attendance WHERE student_name=? AND date=? AND hour=?",
                    (name, date_str, hour),
                ).fetchone()
                
                if not existing:
                    c.execute(
                        "INSERT INTO attendance (student_name, time, date, day_of_week, hour) VALUES (?,?,?,?,?)",
                        (name, time_str, date_str, day_of_week, hour),
                    )

    conn.commit()
    conn.close()
