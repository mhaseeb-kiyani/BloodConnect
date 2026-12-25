from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
import re
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "bloodconnect-development-key")

DATABASE = "bloodconnect.db"


# DATABASE CONNECTION
def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


# DATABASE INITIALIZATION
def initialize_database():
    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'donor'
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS donors (
            donor_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            blood_group TEXT NOT NULL,
            phone TEXT NOT NULL,
            city TEXT NOT NULL,
            availability TEXT NOT NULL DEFAULT 'Available',
            FOREIGN KEY (user_id) REFERENCES users(user_id)
            ON DELETE CASCADE
        )
    """)

    # Create default admin only if it does not exist
    admin_email = "admin@bloodconnect.com"
    admin_password = "Admin@12345"

    existing_admin = connection.execute(
        "SELECT user_id FROM users WHERE email = ?",
        (admin_email,)
    ).fetchone()

    if existing_admin is None:
        hashed_password = generate_password_hash(admin_password)

        connection.execute("""
            INSERT INTO users (name, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        """, (
            "BloodConnect Admin",
            admin_email,
            hashed_password,
            "admin"
        ))

    connection.commit()
    connection.close()


# LOGIN REQUIRED
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# ADMIN REQUIRED
def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in as administrator.")
            return redirect(url_for("login"))

        if session.get("role") != "admin":
            flash("You are not authorized to access this page.")
            return redirect(url_for("home"))

        return function(*args, **kwargs)

    return wrapper


# DONOR REQUIRED
def donor_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in as a donor.")
            return redirect(url_for("login"))

        if session.get("role") != "donor":
            flash("You are not authorized to access this page.")
            return redirect(url_for("home"))

        return function(*args, **kwargs)

    return wrapper


# HOMEPAGE
@app.route("/")
def home():
    return render_template("index.html")


# DONOR REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        blood_group = request.form.get("blood_group", "").strip()
        city = request.form.get("city", "").strip()

        if not all([name, email, password, phone, blood_group, city]):
            flash("Please fill in all fields.")
            return redirect(url_for("register"))

        if not re.fullmatch(r"[A-Za-z0-9._%+-]+@gmail\.com", email):
            flash("Email must be a valid Gmail address ending with @gmail.com.")
            return redirect(url_for("register"))

        if not re.fullmatch(r"03\d{9}", phone):
            flash("Phone number must be 11 digits and start with 03.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        if not re.search(r"[A-Z]", password):
            flash("Password must contain at least one uppercase letter.")
            return redirect(url_for("register"))

        if not re.search(r"[a-z]", password):
            flash("Password must contain at least one lowercase letter.")
            return redirect(url_for("register"))

        if not re.search(r"\d", password):
            flash("Password must contain at least one number.")
            return redirect(url_for("register"))

        if not re.search(r"[^A-Za-z0-9]", password):
            flash("Password must contain at least one special character.")
            return redirect(url_for("register"))

        connection = get_db_connection()

        try:
            hashed_password = generate_password_hash(password)

            cursor = connection.execute("""
                INSERT INTO users (name, email, password_hash, role)
                VALUES (?, ?, ?, ?)
            """, (name, email, hashed_password, "donor"))

            user_id = cursor.lastrowid

            connection.execute("""
                INSERT INTO donors
                (user_id, blood_group, phone, city, availability)
                VALUES (?, ?, ?, ?, ?)
            """, (user_id, blood_group, phone, city, "Available"))

            connection.commit()

            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            connection.rollback()
            flash("This email is already registered.")

        finally:
            connection.close()

    return render_template("register.html")


# LOGIN FOR ADMIN AND DONORS
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        user = connection.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        connection.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect(url_for("admin"))

            return redirect(url_for("donor_dashboard"))

        flash("Invalid email or password.")

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


# FIND DONORS
@app.route("/search")
def search():
    blood_group = request.args.get("blood_group", "").strip()
    city = request.args.get("city", "").strip()

    connection = get_db_connection()

    query = """
        SELECT donors.*, users.name
        FROM donors
        JOIN users ON donors.user_id = users.user_id
        WHERE donors.availability = 'Available'
    """

    parameters = []

    if blood_group:
        query += " AND donors.blood_group = ?"
        parameters.append(blood_group)

    if city:
        query += " AND donors.city LIKE ?"
        parameters.append("%" + city + "%")

    donors = connection.execute(query, parameters).fetchall()
    connection.close()

    return render_template("search.html", donors=donors)


# DONOR DASHBOARD
@app.route("/donor-dashboard")
@donor_required
def donor_dashboard():
    connection = get_db_connection()

    donor = connection.execute("""
        SELECT users.name, users.email, donors.*
        FROM users
        JOIN donors ON users.user_id = donors.user_id
        WHERE users.user_id = ?
    """, (session["user_id"],)).fetchone()

    connection.close()

    if donor is None:
        flash("Donor profile was not found.")
        return redirect(url_for("home"))

    return render_template("donor_dashboard.html", donor=donor)


# UPDATE DONOR PROFILE
@app.route("/donor-dashboard/profile", methods=["POST"])
@donor_required
def update_donor_profile():
    phone = request.form.get("phone", "").strip()
    city = request.form.get("city", "").strip()

    if not re.fullmatch(r"03\d{9}", phone):
        flash("Phone number must be 11 digits and start with 03.")
        return redirect(url_for("donor_dashboard"))

    if not city:
        flash("City is required.")
        return redirect(url_for("donor_dashboard"))

    connection = get_db_connection()
    connection.execute("""
        UPDATE donors
        SET phone = ?, city = ?
        WHERE user_id = ?
    """, (phone, city, session["user_id"]))
    connection.commit()
    connection.close()

    flash("Profile updated successfully.")
    return redirect(url_for("donor_dashboard"))


# UPDATE DONOR AVAILABILITY
@app.route("/donor-dashboard/availability", methods=["POST"])
@donor_required
def update_donor_portal_availability():
    availability = request.form.get("availability", "").strip()

    if availability not in ["Available", "Unavailable"]:
        flash("Invalid availability value.")
        return redirect(url_for("donor_dashboard"))

    connection = get_db_connection()
    connection.execute("""
        UPDATE donors
        SET availability = ?
        WHERE user_id = ?
    """, (availability, session["user_id"]))
    connection.commit()
    connection.close()

    flash("Availability updated successfully.")
    return redirect(url_for("donor_dashboard"))


# ADMIN DASHBOARD
@app.route("/admin")
@admin_required
def admin():
    connection = get_db_connection()

    donors = connection.execute("""
        SELECT donors.*, users.name
        FROM donors
        JOIN users ON donors.user_id = users.user_id
        ORDER BY donors.donor_id DESC
    """).fetchall()

    total_donors = len(donors)

    available_donors = sum(
        1 for donor in donors
        if donor["availability"] == "Available"
    )

    unavailable_donors = total_donors - available_donors

    connection.close()

    return render_template(
        "admin.html",
        donors=donors,
        total_donors=total_donors,
        available_donors=available_donors,
        unavailable_donors=unavailable_donors
    )


# UPDATE DONOR FROM ADMIN DASHBOARD
@app.route("/admin/donor/<int:donor_id>/update", methods=["POST"])
@admin_required
def update_donor(donor_id):
    name = request.form.get("name", "").strip()
    blood_group = request.form.get("blood_group", "").strip()
    city = request.form.get("city", "").strip()
    phone = request.form.get("phone", "").strip()
    availability = request.form.get("availability", "").strip()

    if not all([name, blood_group, city, phone, availability]):
        flash("Please fill in all donor fields.")
        return redirect(url_for("admin"))

    if availability not in ["Available", "Unavailable"]:
        flash("Invalid availability value.")
        return redirect(url_for("admin"))

    connection = get_db_connection()

    donor = connection.execute(
        "SELECT user_id FROM donors WHERE donor_id = ?",
        (donor_id,)
    ).fetchone()

    if donor is None:
        connection.close()
        flash("Donor record was not found.")
        return redirect(url_for("admin"))

    connection.execute(
        "UPDATE users SET name = ? WHERE user_id = ?",
        (name, donor["user_id"])
    )
    connection.execute("""
        UPDATE donors
        SET blood_group = ?, city = ?, phone = ?, availability = ?
        WHERE donor_id = ?
    """, (blood_group, city, phone, availability, donor_id))

    connection.commit()
    connection.close()

    flash("Donor record updated.")
    return redirect(url_for("admin"))


# UPDATE DONOR AVAILABILITY FROM ADMIN DASHBOARD
@app.route("/admin/donor/<int:donor_id>/availability", methods=["POST"])
@admin_required
def update_donor_availability(donor_id):
    availability = request.form.get("availability", "").strip()

    if availability not in ["Available", "Unavailable"]:
        flash("Invalid availability value.")
        return redirect(url_for("admin"))

    connection = get_db_connection()
    connection.execute(
        "UPDATE donors SET availability = ? WHERE donor_id = ?",
        (availability, donor_id)
    )
    connection.commit()
    connection.close()

    flash("Donor availability updated.")
    return redirect(url_for("admin"))


# DELETE DONOR FROM ADMIN DASHBOARD
@app.route("/admin/donor/<int:donor_id>/delete", methods=["POST"])
@admin_required
def delete_donor(donor_id):
    connection = get_db_connection()

    donor = connection.execute(
        "SELECT user_id FROM donors WHERE donor_id = ?",
        (donor_id,)
    ).fetchone()

    if donor is None:
        connection.close()
        flash("Donor record was not found.")
        return redirect(url_for("admin"))

    user = connection.execute(
        "SELECT user_id FROM users WHERE user_id = ?",
        (donor["user_id"],)
    ).fetchone()

    if user is not None:
        connection.execute(
            "DELETE FROM users WHERE user_id = ?",
            (donor["user_id"],)
        )
    else:
        connection.execute(
            "DELETE FROM donors WHERE donor_id = ?",
            (donor_id,)
        )

    connection.commit()
    connection.close()

    flash("Donor record deleted.")
    return redirect(url_for("admin"))


# RUN APPLICATION
if __name__ == "__main__":
    initialize_database()
    app.run(host="0.0.0.0", port=5000, debug=True)

