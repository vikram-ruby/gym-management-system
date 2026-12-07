import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "gym.db"


# DATABASE CONNECTION
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# 1. DASHBOARD
def dashboard():
    conn = get_connection()
    cursor = conn.cursor()

    members = cursor.execute(
        "SELECT COUNT(*) FROM Member"
    ).fetchone()[0]

    trainers = cursor.execute(
        "SELECT COUNT(*) FROM Trainer"
    ).fetchone()[0]

    plans = cursor.execute(
        "SELECT COUNT(*) FROM MembershipPlan"
    ).fetchone()[0]

    attendance = cursor.execute(
        """SELECT COUNT(*) FROM Attendance
           WHERE attendance_date = DATE('now')
           AND status = 'Present'"""
    ).fetchone()[0]

    expired = cursor.execute(
        """SELECT COUNT(*) FROM Member
           WHERE membership_end < DATE('now')"""
    ).fetchone()[0]

    conn.close()

    print("\n========== GYM DASHBOARD ==========")
    print("Total Members       :", members)
    print("Total Trainers      :", trainers)
    print("Membership Plans    :", plans)
    print("Today's Attendance  :", attendance)
    print("Expired Memberships :", expired)
    print("==================================")


# 2. VIEW ALL MEMBERS
def view_members():
    conn = get_connection()

    result = conn.execute(
        """SELECT m.member_id, m.name, m.age, m.gender,
                  m.phone, p.plan_name, t.trainer_name,
                  m.membership_end
           FROM Member m
           JOIN MembershipPlan p ON m.plan_id = p.plan_id
           LEFT JOIN Trainer t ON m.trainer_id = t.trainer_id"""
    ).fetchall()

    conn.close()

    print("\n========== ALL MEMBERS ==========")

    if not result:
        print("No members found.")
        return

    for member in result:
        print("\nMember ID :", member[0])
        print("Name      :", member[1])
        print("Age       :", member[2])
        print("Gender    :", member[3])
        print("Phone     :", member[4])
        print("Plan      :", member[5])
        print("Trainer   :", member[6])
        print("Expires   :", member[7])
        print("--------------------------------")


# 3. ADD NEW MEMBER
def add_member():
    print("\n========== ADD NEW MEMBER ==========")

    name = input("Enter member name: ").strip()

    try:
        age = int(input("Enter age: "))
        if age < 16:
            print("Member must be at least 16 years old.")
            return
    except ValueError:
        print("Age must be a number.")
        return

    gender = input("Enter gender: ").strip()
    phone = input("Enter phone number: ").strip()

    if not name or not gender or not phone:
        print("All fields are required.")
        return

    conn = get_connection()

    try:
        plans = conn.execute(
            """SELECT plan_id, plan_name,
                      duration_months, price
               FROM MembershipPlan"""
        ).fetchall()

        if not plans:
            print("No membership plans available.")
            return

        print("\nAvailable Membership Plans:")

        for plan in plans:
            print(
                f"{plan[0]}. {plan[1]} - "
                f"{plan[2]} months - Rs.{plan[3]}"
            )

        try:
            plan_id = int(input("Choose plan ID: "))
        except ValueError:
            print("Invalid plan ID.")
            return

        plan_exists = conn.execute(
            "SELECT 1 FROM MembershipPlan WHERE plan_id = ?",
            (plan_id,)
        ).fetchone()

        if not plan_exists:
            print("Selected plan does not exist.")
            return

        trainers = conn.execute(
            """SELECT trainer_id, trainer_name, specialization
               FROM Trainer"""
        ).fetchall()

        if not trainers:
            print("No trainers available.")
            return

        print("\nAvailable Trainers:")

        for trainer in trainers:
            print(
                f"{trainer[0]}. {trainer[1]} - "
                f"{trainer[2]}"
            )

        try:
            trainer_id = int(input("Choose trainer ID: "))
        except ValueError:
            print("Invalid trainer ID.")
            return

        trainer_exists = conn.execute(
            "SELECT 1 FROM Trainer WHERE trainer_id = ?",
            (trainer_id,)
        ).fetchone()

        if not trainer_exists:
            print("Selected trainer does not exist.")
            return

        conn.execute(
            """INSERT INTO Member
               (name, age, gender, phone, join_date, plan_id,
                trainer_id, membership_start, membership_end)
               VALUES (?, ?, ?, ?, DATE('now'), ?, ?,
                       DATE('now'),
                       DATE('now', '+' ||
                       (SELECT duration_months
                        FROM MembershipPlan
                        WHERE plan_id = ?) || ' months'))""",
            (name, age, gender, phone,
             plan_id, trainer_id, plan_id)
        )

        conn.commit()
        print("\nMember registered successfully!")

    except sqlite3.IntegrityError as e:
        print("\nCould not register member:", e)

    finally:
        conn.close()


# 4. MARK ATTENDANCE
def mark_attendance():
    conn = get_connection()

    print("\n========== MARK ATTENDANCE ==========")

    try:
        members = conn.execute(
            """SELECT member_id, name
               FROM Member
               ORDER BY member_id"""
        ).fetchall()

        if not members:
            print("No members registered.")
            return

        print("\nRegistered Members:")

        for member in members:
            print(f"{member[0]}. {member[1]}")

        try:
            member_id = int(input("\nEnter Member ID: "))
        except ValueError:
            print("Please enter a valid member ID.")
            return

        member = conn.execute(
            "SELECT name FROM Member WHERE member_id = ?",
            (member_id,)
        ).fetchone()

        if member is None:
            print("Member ID not found.")
            return

        print("\n1. Present")
        print("2. Absent")

        choice = input("Select attendance status: ")

        if choice == "1":
            status = "Present"
        elif choice == "2":
            status = "Absent"
        else:
            print("Invalid choice.")
            return

        conn.execute(
            """INSERT INTO Attendance
               (member_id, attendance_date, status)
               VALUES (?, DATE('now'), ?)""",
            (member_id, status)
        )

        conn.commit()

        print(
            f"\nAttendance marked successfully "
            f"for {member[0]}!"
        )

    except sqlite3.IntegrityError:
        print(
            "\nAttendance has already been marked "
            "for this member today."
        )

    finally:
        conn.close()

# 5. SEARCH MEMBER
def search_member():
    conn = get_connection()

    print("\n========== SEARCH MEMBER ==========")

    search = input("Enter member name or phone number: ").strip()

    result = conn.execute(
        """SELECT m.member_id, m.name, m.age, m.gender,
                  m.phone, p.plan_name, t.trainer_name,
                  m.membership_end
           FROM Member m
           JOIN MembershipPlan p ON m.plan_id = p.plan_id
           LEFT JOIN Trainer t ON m.trainer_id = t.trainer_id
           WHERE m.name LIKE ? OR m.phone LIKE ?""",
        ('%' + search + '%', '%' + search + '%')
    ).fetchall()

    conn.close()

    if not result:
        print("\nNo matching member found.")
        return

    print("\n========== SEARCH RESULTS ==========")

    for member in result:
        print("\nMember ID :", member[0])
        print("Name      :", member[1])
        print("Age       :", member[2])
        print("Gender    :", member[3])
        print("Phone     :", member[4])
        print("Plan      :", member[5])
        print("Trainer   :", member[6])
        print("Expires   :", member[7])
        print("--------------------------------")
# 6. UPDATE MEMBER DETAILS
def update_member():
    conn = get_connection()

    print("\n========== UPDATE MEMBER ==========")

    members = conn.execute(
        "SELECT member_id, name, phone FROM Member"
    ).fetchall()

    if not members:
        print("No members available.")
        conn.close()
        return

    print("\nRegistered Members:")

    for member in members:
        print(f"{member[0]}. {member[1]} - {member[2]}")

    try:
        member_id = int(input("\nEnter Member ID to update: "))
    except ValueError:
        print("Invalid Member ID.")
        conn.close()
        return

    member = conn.execute(
        """SELECT name, age, gender, phone, plan_id, trainer_id
           FROM Member WHERE member_id = ?""",
        (member_id,)
    ).fetchone()

    if member is None:
        print("Member not found.")
        conn.close()
        return

    print("\nCurrent Member Details:")
    print("1. Name:", member[0])
    print("2. Age:", member[1])
    print("3. Gender:", member[2])
    print("4. Phone:", member[3])

    print("\nWhich detail do you want to update?")
    print("1. Name")
    print("2. Age")
    print("3. Gender")
    print("4. Phone")
    print("5. Membership Plan")
    print("6. Trainer")

    choice = input("\nEnter your choice: ")

    try:
        if choice == "1":
            value = input("Enter new name: ").strip()
            if not value:
                print("Name cannot be empty.")
                return

            conn.execute(
                "UPDATE Member SET name = ? WHERE member_id = ?",
                (value, member_id)
            )

        elif choice == "2":
            value = int(input("Enter new age: "))
            if value < 16:
                print("Age must be at least 16.")
                return

            conn.execute(
                "UPDATE Member SET age = ? WHERE member_id = ?",
                (value, member_id)
            )

        elif choice == "3":
            value = input("Enter new gender: ").strip()
            if not value:
                print("Gender cannot be empty.")
                return

            conn.execute(
                "UPDATE Member SET gender = ? WHERE member_id = ?",
                (value, member_id)
            )

        elif choice == "4":
            value = input("Enter new phone number: ").strip()
            if not value:
                print("Phone cannot be empty.")
                return

            conn.execute(
                "UPDATE Member SET phone = ? WHERE member_id = ?",
                (value, member_id)
            )

        elif choice == "5":
            plans = conn.execute(
                "SELECT plan_id, plan_name FROM MembershipPlan"
            ).fetchall()

            print("\nAvailable Plans:")
            for plan in plans:
                print(f"{plan[0]}. {plan[1]}")

            value = int(input("Enter new plan ID: "))

            plan_exists = conn.execute(
                "SELECT 1 FROM MembershipPlan WHERE plan_id = ?",
                (value,)
            ).fetchone()

            if not plan_exists:
                print("Invalid plan ID.")
                return

            conn.execute(
                "UPDATE Member SET plan_id = ? WHERE member_id = ?",
                (value, member_id)
            )

        elif choice == "6":
            trainers = conn.execute(
                "SELECT trainer_id, trainer_name FROM Trainer"
            ).fetchall()

            print("\nAvailable Trainers:")
            for trainer in trainers:
                print(f"{trainer[0]}. {trainer[1]}")

            value = int(input("Enter new trainer ID: "))

            trainer_exists = conn.execute(
                "SELECT 1 FROM Trainer WHERE trainer_id = ?",
                (value,)
            ).fetchone()

            if not trainer_exists:
                print("Invalid trainer ID.")
                return

            conn.execute(
                "UPDATE Member SET trainer_id = ? WHERE member_id = ?",
                (value, member_id)
            )

        else:
            print("Invalid choice.")
            return

        conn.commit()
        print("\nMember details updated successfully!")

    except ValueError:
        print("Please enter a valid value.")

    except sqlite3.IntegrityError as e:
        print("Update failed:", e)

    finally:
        conn.close()

# 7. VIEW ATTENDANCE RECORDS
def view_attendance():
    conn = get_connection()

    records = conn.execute(
        """SELECT a.attendance_id, m.name,
                  a.attendance_date, a.status
           FROM Attendance a
           JOIN Member m ON a.member_id = m.member_id
           ORDER BY a.attendance_date DESC,
                    a.attendance_id DESC"""
    ).fetchall()

    conn.close()

    print("\n========== ATTENDANCE RECORDS ==========")

    if not records:
        print("No attendance records found.")
        return

    for record in records:
        print("\nRecord ID :", record[0])
        print("Member    :", record[1])
        print("Date      :", record[2])
        print("Status    :", record[3])
        print("--------------------------------------")

# 8. DELETE MEMBER
def delete_member():
    conn = get_connection()

    print("\n========== DELETE MEMBER ==========")

    members = conn.execute(
        "SELECT member_id, name, phone FROM Member"
    ).fetchall()

    if not members:
        print("No members available.")
        conn.close()
        return

    print("\nRegistered Members:")

    for member in members:
        print(f"{member[0]}. {member[1]} - {member[2]}")

    try:
        member_id = int(input("\nEnter Member ID to delete: "))
    except ValueError:
        print("Invalid Member ID.")
        conn.close()
        return

    member = conn.execute(
        "SELECT name FROM Member WHERE member_id = ?",
        (member_id,)
    ).fetchone()

    if member is None:
        print("Member not found.")
        conn.close()
        return

    confirm = input(
        f"Are you sure you want to delete {member[0]}? (yes/no): "
    ).strip().lower()

    if confirm != "yes":
        print("Deletion cancelled.")
        conn.close()
        return

    try:
        # Delete the member's attendance records first
        conn.execute(
            "DELETE FROM Attendance WHERE member_id = ?",
            (member_id,)
        )

        # Delete the member
        conn.execute(
            "DELETE FROM Member WHERE member_id = ?",
            (member_id,)
        )

        conn.commit()
        print("\nMember deleted successfully!")

    except sqlite3.Error as e:
        conn.rollback()
        print("Deletion failed:", e)

    finally:
        conn.close()

def view_trainers():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT trainer_id, trainer_name, specialization, phone
        FROM Trainer
    """)

    trainers = cursor.fetchall()
    conn.close()

    print("\n--- TRAINER DETAILS ---")

    if not trainers:
        print("No trainers found.")
        return

    for trainer in trainers:
        print(f"""
Trainer ID: {trainer[0]}
Name: {trainer[1]}
Specialization: {trainer[2]}
Phone: {trainer[3]}
------------------------
""")

def view_plans():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT plan_id, plan_name, duration_months, price
        FROM MembershipPlan
    """)

    plans = cursor.fetchall()
    conn.close()

    print("\n--- MEMBERSHIP PLANS ---")

    if not plans:
        print("No membership plans found.")
        return

    for plan in plans:
        print(f"""
Plan ID: {plan[0]}
Plan Name: {plan[1]}
Duration: {plan[2]} month(s)
Price: ₹{plan[3]}
------------------------
""")

# 11. ADD NEW TRAINER
def add_trainer():
    print("\n========== ADD NEW TRAINER ==========")

    name = input("Enter trainer name: ").strip()
    specialization = input("Enter specialization: ").strip()
    phone = input("Enter phone number: ").strip()

    if not name or not specialization or not phone:
        print("All fields are required.")
        return

    conn = get_connection()

    try:
        conn.execute(
            """INSERT INTO Trainer
               (trainer_name, specialization, phone)
               VALUES (?, ?, ?)""",
            (name, specialization, phone)
        )

        conn.commit()
        print("Trainer added successfully!")

    except sqlite3.IntegrityError as e:
        print("Could not add trainer:", e)

    finally:
        conn.close()


# 12. ADD MEMBERSHIP PLAN
def add_plan():
    print("\n========== ADD MEMBERSHIP PLAN ==========")

    name = input("Enter plan name: ").strip()

    try:
        duration = int(input("Enter duration in months: "))
        price = float(input("Enter plan price: "))

        if duration <= 0 or price < 0:
            print("Duration must be positive and price cannot be negative.")
            return

    except ValueError:
        print("Please enter valid numeric values.")
        return

    conn = get_connection()

    try:
        conn.execute(
            """INSERT INTO MembershipPlan
               (plan_name, duration_months, price)
               VALUES (?, ?, ?)""",
            (name, duration, price)
        )

        conn.commit()
        print("Membership plan added successfully!")

    except sqlite3.IntegrityError as e:
        print("Could not add plan:", e)

    finally:
        conn.close()


# 13. DELETE TRAINER
def delete_trainer():
    conn = get_connection()

    trainers = conn.execute(
        "SELECT trainer_id, trainer_name FROM Trainer"
    ).fetchall()

    print("\n========== DELETE TRAINER ==========")

    if not trainers:
        print("No trainers available.")
        conn.close()
        return

    for trainer in trainers:
        print(f"{trainer[0]}. {trainer[1]}")

    try:
        trainer_id = int(input("Enter Trainer ID to delete: "))
    except ValueError:
        print("Invalid Trainer ID.")
        conn.close()
        return

    trainer = conn.execute(
        "SELECT trainer_name FROM Trainer WHERE trainer_id = ?",
        (trainer_id,)
    ).fetchone()

    if trainer is None:
        print("Trainer not found.")
        conn.close()
        return

    confirm = input(
        f"Delete trainer {trainer[0]}? (yes/no): "
    ).strip().lower()

    if confirm != "yes":
        print("Deletion cancelled.")
        conn.close()
        return

    try:
        conn.execute(
            "DELETE FROM Trainer WHERE trainer_id = ?",
            (trainer_id,)
        )

        conn.commit()
        print("Trainer deleted successfully!")

    except sqlite3.IntegrityError:
        print("Cannot delete trainer. Reassign their members first.")

    finally:
        conn.close()


# 14. DELETE MEMBERSHIP PLAN
def delete_plan():
    conn = get_connection()

    plans = conn.execute(
        "SELECT plan_id, plan_name FROM MembershipPlan"
    ).fetchall()

    print("\n========== DELETE MEMBERSHIP PLAN ==========")

    if not plans:
        print("No membership plans available.")
        conn.close()
        return

    for plan in plans:
        print(f"{plan[0]}. {plan[1]}")

    try:
        plan_id = int(input("Enter Plan ID to delete: "))
    except ValueError:
        print("Invalid Plan ID.")
        conn.close()
        return

    plan = conn.execute(
        "SELECT plan_name FROM MembershipPlan WHERE plan_id = ?",
        (plan_id,)
    ).fetchone()

    if plan is None:
        print("Plan not found.")
        conn.close()
        return

    confirm = input(
        f"Delete plan {plan[0]}? (yes/no): "
    ).strip().lower()

    if confirm != "yes":
        print("Deletion cancelled.")
        conn.close()
        return

    try:
        conn.execute(
            "DELETE FROM MembershipPlan WHERE plan_id = ?",
            (plan_id,)
        )

        conn.commit()
        print("Membership plan deleted successfully!")

    except sqlite3.IntegrityError:
        print("Cannot delete plan. Members are currently using it.")

    finally:
        conn.close()


# 15. MEMBER-WISE ATTENDANCE SUMMARY
def attendance_summary():
    conn = get_connection()

    records = conn.execute(
        """SELECT m.member_id, m.name,
                  COUNT(a.attendance_id),
                  SUM(CASE WHEN a.status = 'Present'
                           THEN 1 ELSE 0 END),
                  SUM(CASE WHEN a.status = 'Absent'
                           THEN 1 ELSE 0 END)
           FROM Member m
           LEFT JOIN Attendance a ON m.member_id = a.member_id
           GROUP BY m.member_id, m.name
           ORDER BY m.member_id"""
    ).fetchall()

    conn.close()

    print("\n========== ATTENDANCE SUMMARY ==========")

    if not records:
        print("No members found.")
        return

    for record in records:
        print("\nMember ID       :", record[0])
        print("Member Name     :", record[1])
        print("Total Records   :", record[2])
        print("Present         :", record[3] or 0)
        print("Absent          :", record[4] or 0)
        print("--------------------------------------")


def member_plan_report():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT Member.name,
               MembershipPlan.plan_name,
               Trainer.trainer_name,
               Member.membership_start,
               Member.membership_end
        FROM Member
        JOIN MembershipPlan
        ON Member.plan_id = MembershipPlan.plan_id
        LEFT JOIN Trainer
        ON Member.trainer_id = Trainer.trainer_id
    """)

    rows = cursor.fetchall()
    conn.close()

    print("\n--- MEMBER PLAN AND TRAINER REPORT ---")

    for row in rows:
        print(f"""
Member: {row[0]}
Plan: {row[1]}
Trainer: {row[2] or 'Not Assigned'}
Start Date: {row[3]}
End Date: {row[4]}
-------------------------
""")

def expired_members_report():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name, phone, membership_end
        FROM Member
        WHERE membership_end < DATE('now')
    """)

    rows = cursor.fetchall()
    conn.close()

    print("\n--- EXPIRED MEMBERSHIPS ---")

    if not rows:
        print("No expired memberships found.")
        return

    for row in rows:
        print(f"Name: {row[0]} | Phone: {row[1]} | Expiry: {row[2]}")

def plan_revenue_report():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT MembershipPlan.plan_name,
               COUNT(Member.member_id),
               MembershipPlan.price,
               COUNT(Member.member_id) * MembershipPlan.price
        FROM MembershipPlan
        LEFT JOIN Member
        ON MembershipPlan.plan_id = Member.plan_id
        GROUP BY MembershipPlan.plan_id
    """)

    rows = cursor.fetchall()
    conn.close()

    print("\n--- PLAN REVENUE REPORT ---")

    for row in rows:
        print(f"""
Plan: {row[0]}
Members: {row[1]}
Plan Price: ₹{row[2]}
Estimated Revenue: ₹{row[3]}
-------------------------
""")

def member_attendance_report():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT Member.name,
               COUNT(Attendance.attendance_id),
               SUM(CASE WHEN Attendance.status = 'Present'
                   THEN 1 ELSE 0 END),
               SUM(CASE WHEN Attendance.status = 'Absent'
                   THEN 1 ELSE 0 END)
        FROM Member
        LEFT JOIN Attendance
        ON Member.member_id = Attendance.member_id
        GROUP BY Member.member_id
    """)

    rows = cursor.fetchall()
    conn.close()

    print("\n--- MEMBER ATTENDANCE REPORT ---")

    for row in rows:
        print(f"""
Member: {row[0]}
Total Records: {row[1]}
Present: {row[2] or 0}
Absent: {row[3] or 0}
-------------------------
""")

#main fuction
def main_menu():
    while True:
        print("\n===== GYM MANAGEMENT SYSTEM =====")
        print("1. View Dashboard")
        print("2. View All Members")
        print("3. Add New Member")
        print("4. Mark Attendance")
        print("5. Search Member")
        print("6. Update Member Details")
        print("7. View attendence records")
        print("8. Delete")
        print("9. View Trainers")
        print("10. View Membership Plans")
        print("11. Add New Trainer")
        print("12. Add Membership Plan")
        print("13. Delete Trainer")
        print("14. Delete Membership Plan")
        print("15. Attendance Summary")
        print("16. Member plan report")
        print("17. expiered member report")
        print("18. plan revenue report")
        print("19. Member attendence report")
        print("20. exit")

        choice = input("\nEnter your choice: ")
        print("DEBUG: You selected:", repr(choice))
        print("DEBUG: Reached menu selection.")

        if choice == "1":
            dashboard()
        elif choice == "2":
            view_members()
        elif choice == "3":
            add_member()
        elif choice == "4":
            mark_attendance()
        elif choice == "5":
            search_member()
        elif choice == "6":
            update_member()
        elif choice == "7":
            view_attendance()
        elif choice == "8":
            delete_member()

        elif choice == "9":
            view_trainers()
        elif choice == "10":
            view_plans()
        elif choice == "11":
            add_trainer()

        elif choice =="12":
            add_plan()
        elif choice == "13":
            delete_trainer()
        elif choice == "14":
            delete_plan()
        elif choice == "15":
            attendance_summary()
        
        elif choice == "16":
            member_plan_report()

        elif choice == "17":
            expired_members_report()

        elif choice == "18":
            plan_revenue_report()

        elif choice == "19":
            member_attendance_report()
        elif choice == "20":
                    print("Thank you for using Gym Management System!")
                    break
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main_menu()
