from flask import Flask, render_template, request, redirect, url_for, flash
from flask import Flask, render_template
import sqlite3
from pathlib import Path

app = Flask(__name__)

DB_PATH = Path(__file__).parent / "gym.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def initialize_database():
    conn = get_connection()

    table_exists = conn.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type='table' AND name='Member'"
    ).fetchone()

    if not table_exists:
        schema_path = Path(__file__).parent / "schema.sql"
        conn.executescript(schema_path.read_text())

    conn.close()


initialize_database()


@app.route("/")
def home():
    conn = get_connection()

    total_members = conn.execute(
        "SELECT COUNT(*) FROM Member"
    ).fetchone()[0]

    total_trainers = conn.execute(
        "SELECT COUNT(*) FROM Trainer"
    ).fetchone()[0]

    total_plans = conn.execute(
        "SELECT COUNT(*) FROM MembershipPlan"
    ).fetchone()[0]

    today_attendance = conn.execute("""
        SELECT COUNT(*)
        FROM Attendance
        WHERE attendance_date = DATE('now')
        AND status = 'Present'
    """).fetchone()[0]

    members = conn.execute("""
        SELECT Member.member_id,
               Member.name,
               Member.phone,
               MembershipPlan.plan_name
        FROM Member
        JOIN MembershipPlan
        ON Member.plan_id = MembershipPlan.plan_id
        ORDER BY Member.member_id DESC
    """).fetchall()

    conn.close()

    return render_template(
        "index.html",
        total_members=total_members,
        total_trainers=total_trainers,
        total_plans=total_plans,
        today_attendance=today_attendance,
        members=members
    )

@app.route("/add_member", methods=["GET", "POST"])
def add_member():
    conn = get_connection()

    plans = conn.execute(
        "SELECT plan_id, plan_name, duration_months FROM MembershipPlan"
    ).fetchall()

    trainers = conn.execute(
        "SELECT trainer_id, trainer_name FROM Trainer"
    ).fetchall()

    if request.method == "POST":
        from datetime import date
        import calendar

        name = request.form["name"].strip()
        age = int(request.form["age"])
        gender = request.form["gender"]
        phone = request.form["phone"].strip()
        plan_id = int(request.form["plan_id"])
        trainer_id = request.form.get("trainer_id") or None

        plan = conn.execute("""
            SELECT duration_months
            FROM MembershipPlan
            WHERE plan_id = ?
        """, (plan_id,)).fetchone()

        if not name or age < 16 or not plan:
            conn.close()
            return "Invalid member details or membership plan."

        start = date.today()
        month = start.month - 1 + plan["duration_months"]
        year = start.year + month // 12
        month = month % 12 + 1
        day = min(start.day, calendar.monthrange(year, month)[1])
        end = date(year, month, day)

        try:
            conn.execute("""
                INSERT INTO Member
                (name, age, gender, phone, plan_id, trainer_id,
                 membership_start, membership_end)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                name, age, gender, phone, plan_id, trainer_id,
                start.isoformat(), end.isoformat()
            ))

            conn.commit()
            conn.close()
            return redirect(url_for("home"))

        except sqlite3.IntegrityError:
            conn.close()
            return "Phone number already exists. Please use another."

    conn.close()

    return render_template(
        "add_member.html",
        plans=plans,
        trainers=trainers
    )


@app.route("/search_member", methods=["GET", "POST"])
def search_member():
    results = []
    search = ""

    conn = get_connection()

    if request.method == "POST":
        search = request.form["search"].strip()

        results = conn.execute("""
            SELECT Member.member_id,
                   Member.name,
                   Member.phone,
                   MembershipPlan.plan_name,
                   Member.membership_end
            FROM Member
            JOIN MembershipPlan
            ON Member.plan_id = MembershipPlan.plan_id
            WHERE Member.name LIKE ?
               OR Member.phone LIKE ?
        """, (f"%{search}%", f"%{search}%")).fetchall()

    conn.close()

    return render_template(
        "search_member.html",
        results=results,
        search=search
    )


@app.route("/mark_attendance", methods=["GET", "POST"])
def mark_attendance():
    message = ""
    conn = get_connection()

    members = conn.execute("""
        SELECT member_id, name
        FROM Member
        ORDER BY name
    """).fetchall()

    if request.method == "POST":
        member_id = request.form["member_id"]
        status = request.form["status"]

        if status not in ("Present", "Absent"):
            conn.close()
            return "Invalid attendance status."

        try:
            conn.execute("""
                INSERT INTO Attendance
                (member_id, attendance_date, status)
                VALUES (?, DATE('now'), ?)
            """, (member_id, status))

            conn.commit()
            message = "Attendance marked successfully!"

        except sqlite3.IntegrityError:
            message = "Attendance already marked for this member today."

    conn.close()

    return render_template(
        "mark_attendance.html",
        members=members,
        message=message
    )


@app.route("/trainers")
def trainers():
    conn = get_connection()

    trainers = conn.execute("""
        SELECT trainer_id, trainer_name, specialization, phone
        FROM Trainer
        ORDER BY trainer_id
    """).fetchall()

    conn.close()

    return render_template("trainers.html", trainers=trainers)


@app.route("/plans")
def plans():
    conn = get_connection()

    plans = conn.execute("""
        SELECT plan_id, plan_name, duration_months, price
        FROM MembershipPlan
        ORDER BY plan_id
    """).fetchall()

    conn.close()

    return render_template("plans.html", plans=plans)


@app.route("/delete_member", methods=["GET", "POST"])
def delete_member():
    message = ""
    conn = get_connection()

    members = conn.execute("""
        SELECT member_id, name, phone
        FROM Member
        ORDER BY member_id
    """).fetchall()

    if request.method == "POST":
        member_id = request.form["member_id"]

        try:
            conn.execute("""
                DELETE FROM Attendance
                WHERE member_id = ?
            """, (member_id,))

            conn.execute("""
                DELETE FROM Member
                WHERE member_id = ?
            """, (member_id,))

            conn.commit()
            message = "Member deleted successfully!"

        except sqlite3.Error as e:
            conn.rollback()
            message = f"Error deleting member: {e}"

        members = conn.execute("""
            SELECT member_id, name, phone
            FROM Member
            ORDER BY member_id
        """).fetchall()

    conn.close()

    return render_template(
        "delete_member.html",
        members=members,
        message=message
    )



if __name__ == "__main__":
    app.run(debug=True)
