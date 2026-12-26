# database.py
# Handles all database operations for the Smart Grade What-If Tool.

import glob
import os
import sqlite3
import tempfile
import threading
import time
import uuid

DEFAULT_DB_NAME = "grades.db"
DEMO_PREFIX = "smart_grade_demo_"

# Each thread (one per visitor session) can point to its own database file.
_local = threading.local()


def use_database(path):
    """Choose which database file the current thread uses."""
    _local.path = path


def get_connection():
    """Create and return a connection to the selected SQLite database."""
    return sqlite3.connect(getattr(_local, "path", DEFAULT_DB_NAME))


def create_tables():
    """Create the courses, components and grade_history tables if they don't exist yet."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS courses (
            course_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL,
            semester TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS components (
            component_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            component_name TEXT NOT NULL,
            weight_percent REAL NOT NULL,
            score_obtained REAL,
            is_completed BOOLEAN NOT NULL DEFAULT 0,
            FOREIGN KEY (course_id) REFERENCES courses (course_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS grade_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_name TEXT NOT NULL,
            semester TEXT NOT NULL,
            final_grade REAL NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# ---------- Course functions (FR-01) ----------

def add_course(course_name, semester):
    """Insert a new course and return its new course_id."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO courses (course_name, semester) VALUES (?, ?)",
        (course_name, semester)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def get_courses():
    """Return all courses as a list of tuples (course_id, course_name, semester)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM courses")
    result = cursor.fetchall()
    conn.close()
    return result


def update_course(course_id, course_name, semester):
    """Update an existing course's name and semester."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE courses SET course_name = ?, semester = ? WHERE course_id = ?",
        (course_name, semester, course_id)
    )
    conn.commit()
    conn.close()


def delete_course(course_id):
    """Delete a course along with all of its related components."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM components WHERE course_id = ?", (course_id,))
    cursor.execute("DELETE FROM courses WHERE course_id = ?", (course_id,))
    conn.commit()
    conn.close()


# ---------- Component functions (FR-02) ----------

def add_component(course_id, component_name, weight_percent, score_obtained, is_completed):
    """Insert a new assessment component for a given course."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO components
           (course_id, component_name, weight_percent, score_obtained, is_completed)
           VALUES (?, ?, ?, ?, ?)""",
        (course_id, component_name, weight_percent, score_obtained, is_completed)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def get_components(course_id):
    """Return all components belonging to a specific course."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM components WHERE course_id = ?", (course_id,))
    result = cursor.fetchall()
    conn.close()
    return result


def update_component(component_id, component_name, weight_percent, score_obtained, is_completed):
    """Update an existing component's details."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE components
           SET component_name = ?, weight_percent = ?, score_obtained = ?, is_completed = ?
           WHERE component_id = ?""",
        (component_name, weight_percent, score_obtained, is_completed, component_id)
    )
    conn.commit()
    conn.close()


def delete_component(component_id):
    """Delete a single component."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM components WHERE component_id = ?", (component_id,))
    conn.commit()
    conn.close()


# ---------- History functions (FR-08) ----------

def add_history(course_name, semester, final_grade):
    """Save a final grade. If the same course and semester already exist, replace it."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM grade_history WHERE course_name = ? AND semester = ?",
        (course_name, semester)
    )
    cursor.execute(
        "INSERT INTO grade_history (course_name, semester, final_grade) VALUES (?, ?, ?)",
        (course_name, semester, final_grade)
    )
    conn.commit()
    conn.close()


def get_history():
    """Return all saved results as tuples (history_id, course_name, semester, final_grade)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM grade_history ORDER BY history_id")
    result = cursor.fetchall()
    conn.close()
    return result


def delete_history(history_id):
    """Delete a single saved result."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM grade_history WHERE history_id = ?", (history_id,))
    conn.commit()
    conn.close()


# ---------- Demo mode: one private database per visitor ----------

def seed_sample_data():
    """Fill the current database with sample data for the public demo."""
    course_id = add_course("Database Systems", "Semester 3")
    add_component(course_id, "Quiz", 20, 85, True)
    add_component(course_id, "Midterm", 30, 70, True)
    add_component(course_id, "Final Exam", 50, None, False)

    add_history("Programming Fundamentals", "Semester 1", 78)
    add_history("Database Basics", "Semester 1", 82)
    add_history("Data Structures", "Semester 2", 85)


def remove_old_demo_databases(max_age_hours=24):
    """Delete temporary demo databases that have not been used for a long time."""
    limit = time.time() - max_age_hours * 3600
    pattern = os.path.join(tempfile.gettempdir(), f"{DEMO_PREFIX}*.db")
    for file_path in glob.glob(pattern):
        try:
            if os.path.getmtime(file_path) < limit:
                os.remove(file_path)
        except OSError:
            pass


def create_demo_database():
    """Create a new temporary database with sample data and return its path."""
    remove_old_demo_databases()
    path = os.path.join(tempfile.gettempdir(), f"{DEMO_PREFIX}{uuid.uuid4().hex}.db")
    use_database(path)
    create_tables()
    seed_sample_data()
    return path


if __name__ == "__main__":
    create_tables()
    print("Database and tables are ready.")