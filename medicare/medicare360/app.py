import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "medicare360_secret_key"
DB_NAME = "health_portal.db"


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_username TEXT,
            patient_name TEXT,
            doctor_name TEXT,
            date TEXT,
            time TEXT,
            symptoms TEXT,
            status TEXT DEFAULT 'Pending',
            prescription TEXT DEFAULT 'Waiting for doctor review...'
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS emergency_info (
            username TEXT PRIMARY KEY,
            blood_group TEXT,
            family_name TEXT,
            family_phone TEXT,
            hospital_name TEXT,
            hospital_phone TEXT,
            medical_history TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            category TEXT,
            title TEXT,
            time_or_target TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS doctor_status (
            username TEXT PRIMARY KEY,
            doctor_name TEXT,
            status TEXT DEFAULT 'Available',
            timings TEXT DEFAULT '10:00 AM - 05:00 PM'
        )
    """)

    c.execute("INSERT OR IGNORE INTO users (name, username, password, role) VALUES (?, ?, ?, ?)",
              ("Dr. Smith", "doctor1", "1234", "doctor"))
    c.execute("INSERT OR IGNORE INTO users (name, username, password, role) VALUES (?, ?, ?, ?)",
              ("Arun Kumar", "patient1", "1234", "patient"))
    c.execute("INSERT OR IGNORE INTO doctor_status (username, doctor_name, status, timings) VALUES (?, ?, ?, ?)",
              ("doctor1", "Dr. Smith", "Available", "10:00 AM - 05:00 PM"))

    conn.commit()
    conn.close()


@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username").strip()
        password = request.form.get("password").strip()

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password)).fetchone()
        conn.close()

        if user:
            session["username"] = user["username"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect(url_for("doctor_dashboard" if user["role"] == "doctor" else "patient_dashboard"))
        else:
            error = "Invalid username or password."
    return render_template("login.html", error=error)


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        name = request.form.get("name").strip()
        username = request.form.get("username").strip()
        password = request.form.get("password").strip()
        role = request.form.get("role")

        try:
            conn = get_db()
            conn.execute("INSERT INTO users (name, username, password, role) VALUES (?, ?, ?, ?)",
                         (name, username, password, role))
            if role == "doctor":
                conn.execute("INSERT OR IGNORE INTO doctor_status (username, doctor_name) VALUES (?, ?)", (username, name))
            conn.commit()
            conn.close()
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            error = "Username already exists!"
    return render_template("register.html", error=error)


@app.route("/patient")
def patient_dashboard():
    if session.get("role") != "patient":
        return redirect(url_for("login"))

    uname = session["username"]
    conn = get_db()
    emergency = conn.execute("SELECT * FROM emergency_info WHERE username = ?", (uname,)).fetchone()
    reminders = conn.execute("SELECT * FROM reminders WHERE username = ? ORDER BY id DESC", (uname,)).fetchall()
    appointments = conn.execute("SELECT * FROM appointments WHERE patient_username = ? ORDER BY id DESC", (uname,)).fetchall()
    doctors = conn.execute("SELECT * FROM doctor_status").fetchall()
    conn.close()

    return render_template("patient_dashboard.html", name=session["name"], emergency=emergency,
                           reminders=reminders, appointments=appointments, doctors=doctors)


@app.route("/save_emergency", methods=["POST"])
def save_emergency():
    if session.get("role") != "patient":
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("""
        INSERT OR REPLACE INTO emergency_info 
        (username, blood_group, family_name, family_phone, hospital_name, hospital_phone, medical_history)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        session["username"], request.form.get("blood_group"), request.form.get("family_name"),
        request.form.get("family_phone"), request.form.get("hospital_name"),
        request.form.get("hospital_phone"), request.form.get("medical_history")
    ))
    conn.commit()
    conn.close()
    return redirect(url_for("patient_dashboard"))


@app.route("/add_reminder", methods=["POST"])
def add_reminder():
    if session.get("role") != "patient":
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("INSERT INTO reminders (username, category, title, time_or_target) VALUES (?, ?, ?, ?)",
                 (session["username"], request.form.get("category"), request.form.get("title"), request.form.get("time_or_target")))
    conn.commit()
    conn.close()
    return redirect(url_for("patient_dashboard"))


@app.route("/book_appointment", methods=["POST"])
def book_appointment():
    if session.get("role") != "patient":
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("""
        INSERT INTO appointments (patient_username, patient_name, doctor_name, date, time, symptoms)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        session["username"], session["name"], request.form.get("doctor_name"),
        request.form.get("date"), request.form.get("time"), request.form.get("symptoms")
    ))
    conn.commit()
    conn.close()
    return redirect(url_for("patient_dashboard"))


@app.route("/doctor")
def doctor_dashboard():
    if session.get("role") != "doctor":
        return redirect(url_for("login"))

    conn = get_db()
    appointments = conn.execute("""
        SELECT a.*, e.family_phone, e.blood_group, e.hospital_name 
        FROM appointments a 
        LEFT JOIN emergency_info e ON a.patient_username = e.username 
        ORDER BY a.id DESC
    """).fetchall()

    critical_keywords = ["chest", "heart", "breath", "emergency", "severe", "pain", "accident"]
    critical_cases = [
        a for a in appointments
        if any(word in a["symptoms"].lower() for word in critical_keywords)
    ]

    records = conn.execute("""
        SELECT u.name, u.username, e.blood_group, e.medical_history, e.hospital_name, e.family_phone 
        FROM users u LEFT JOIN emergency_info e ON u.username = e.username 
        WHERE u.role = 'patient'
    """).fetchall()

    doc_status = conn.execute("SELECT * FROM doctor_status WHERE username = ?", (session["username"],)).fetchone()
    conn.close()

    return render_template("doctor_dashboard.html", name=session["name"], appointments=appointments,
                           critical_cases=critical_cases, records=records, doc_status=doc_status)


@app.route("/update_appointment/<int:app_id>", methods=["POST"])
def update_appointment(app_id):
    if session.get("role") != "doctor":
        return redirect(url_for("login"))

    status = request.form.get("status")
    prescription = request.form.get("prescription").strip()
    dosage_time = request.form.get("dosage_time", "Morning & Night (After Food)")
    push_reminder = request.form.get("push_reminder")

    conn = get_db()
    conn.execute("UPDATE appointments SET status = ?, prescription = ? WHERE id = ?", (status, prescription, app_id))

    if push_reminder == "yes" and prescription and prescription != "Waiting for doctor review...":
        app_row = conn.execute("SELECT patient_username FROM appointments WHERE id = ?", (app_id,)).fetchone()
        if app_row:
            conn.execute("""
                INSERT INTO reminders (username, category, title, time_or_target) 
                VALUES (?, ?, ?, ?)
            """, (app_row["patient_username"], "Prescribed by " + session["name"], prescription, dosage_time))

    conn.commit()
    conn.close()
    return redirect(url_for("doctor_dashboard"))


@app.route("/update_availability", methods=["POST"])
def update_availability():
    if session.get("role") != "doctor":
        return redirect(url_for("login"))
    conn = get_db()
    conn.execute("""
        INSERT OR REPLACE INTO doctor_status (username, doctor_name, status, timings)
        VALUES (?, ?, ?, ?)
    """, (session["username"], session["name"], request.form.get("status"), request.form.get("timings")))
    conn.commit()
    conn.close()
    return redirect(url_for("doctor_dashboard"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)


