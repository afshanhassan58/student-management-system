from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
import webbrowser
import csv
import os
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "secret"


# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect('students.db')
    cur = conn.cursor()

    # USERS
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            password TEXT,
            role TEXT
        )
    ''')

    # STUDENTS
    cur.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            roll TEXT,
            branch TEXT
        )
    ''')

    # SAFE ADMIN (no overwrite)
    cur.execute("SELECT * FROM users WHERE username=?", ("admin",))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", generate_password_hash("admin"), "admin")
        )

    conn.commit()
    conn.close()


# ---------------- LOGIN ----------------
@app.route("/", methods=["GET", "POST"])
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        conn = sqlite3.connect('students.db')
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username=?", (username,))
        user = cur.fetchone()
        conn.close()

        if user:
            stored_password = user[2]

            # works for BOTH plain + hashed passwords
            if stored_password == password or check_password_hash(stored_password, password):
                session["username"] = user[1]
                session["role"] = user[3]
                return redirect("/dashboard")

        return "Invalid username or password!"

    return render_template("login.html")


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect("/login")

    search = request.args.get("search")

    conn = sqlite3.connect('students.db')
    cur = conn.cursor()

    if search:
        cur.execute("SELECT * FROM students WHERE name LIKE ?", ('%' + search + '%',))
    else:
        cur.execute("SELECT * FROM students")

    students = cur.fetchall()

    # chart data
    cur.execute("SELECT branch, COUNT(*) FROM students GROUP BY branch")
    chart_data = cur.fetchall()

    conn.close()

    return render_template("dashboard.html",
                           students=students,
                           chart_data=chart_data,
                           role=session.get("role"))


# ---------------- ADD ----------------
@app.route("/add_student", methods=["POST"])
def add_student():
    if session.get("role") != "admin":
        return "Only admin allowed!"

    name = request.form.get("name")
    roll = request.form.get("roll")
    branch = request.form.get("branch")

    conn = sqlite3.connect('students.db')
    cur = conn.cursor()

    cur.execute("INSERT INTO students (name, roll, branch) VALUES (?, ?, ?)",
                (name, roll, branch))

    conn.commit()
    conn.close()

    return redirect("/dashboard")


# ---------------- DELETE ----------------
@app.route("/delete_student/<int:id>")
def delete_student(id):
    conn = sqlite3.connect('students.db')
    cur = conn.cursor()

    cur.execute("DELETE FROM students WHERE id=?", (id,))

    conn.commit()
    conn.close()

    return redirect("/dashboard")


# ---------------- EDIT ----------------
@app.route("/edit/<int:id>", methods=["GET", "POST"])
def edit(id):
    conn = sqlite3.connect('students.db')
    cur = conn.cursor()

    if request.method == "POST":
        name = request.form.get("name")
        roll = request.form.get("roll")
        branch = request.form.get("branch")

        cur.execute("UPDATE students SET name=?, roll=?, branch=? WHERE id=?",
                    (name, roll, branch, id))

        conn.commit()
        conn.close()
        return redirect("/dashboard")

    cur.execute("SELECT * FROM students WHERE id=?", (id,))
    student = cur.fetchone()

    conn.close()
    return render_template("edit.html", s=student)


# ---------------- EXPORT CSV ----------------
@app.route("/export")
def export():
    conn = sqlite3.connect('students.db')
    cur = conn.cursor()

    cur.execute("SELECT * FROM students")
    data = cur.fetchall()
    conn.close()

    file_path = "students.csv"

    with open(file_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Name", "Roll", "Branch"])
        writer.writerows(data)

    return send_file(file_path, as_attachment=True)


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------------- RUN ----------------
if __name__ == "__main__":
    init_db()
    webbrowser.open("http://127.0.0.1:5000/login")
    app.run(debug=True)