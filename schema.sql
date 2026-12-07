
PRAGMA foreign_keys = ON;

-- 1. Membership Plans
CREATE TABLE IF NOT EXISTS MembershipPlan (
    plan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_name TEXT NOT NULL UNIQUE,
    duration_months INTEGER NOT NULL CHECK(duration_months > 0),
    price REAL NOT NULL CHECK(price >= 0)
);

-- 2. Trainers
CREATE TABLE IF NOT EXISTS Trainer (
    trainer_id INTEGER PRIMARY KEY AUTOINCREMENT,
    trainer_name TEXT NOT NULL,
    specialization TEXT NOT NULL,
    phone TEXT UNIQUE
);

-- 3. Members
CREATE TABLE IF NOT EXISTS Member (
    member_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    age INTEGER CHECK(age >= 16),
    gender TEXT,
    phone TEXT UNIQUE NOT NULL,
    join_date TEXT NOT NULL DEFAULT (DATE('now')),
    plan_id INTEGER NOT NULL,
    trainer_id INTEGER,
    membership_start TEXT NOT NULL DEFAULT (DATE('now')),
    membership_end TEXT NOT NULL,
    FOREIGN KEY (plan_id) REFERENCES MembershipPlan(plan_id),
    FOREIGN KEY (trainer_id) REFERENCES Trainer(trainer_id)
);

-- 4. Attendance
CREATE TABLE IF NOT EXISTS Attendance (
    attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL,
    attendance_date TEXT NOT NULL DEFAULT (DATE('now')),
    status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
    UNIQUE(member_id, attendance_date),
    FOREIGN KEY (member_id) REFERENCES Member(member_id)
);

