
from flask import Flask, render_template, redirect, url_for, session, flash
import sqlite3
import qrcode
import os
import secrets

app = Flask(
    __name__,
    template_folder="htmlfiles",
    static_folder="assets"
)

app.secret_key = secrets.token_hex(32)

DATABASE = "library.db"
QR_FOLDER = "assets/qrcodes"

os.makedirs(QR_FOLDER, exist_ok=True)


# Database connection
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# Initialize database
def initialize_database():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS seats (
            id INTEGER PRIMARY KEY,
            status TEXT DEFAULT 'Available',
            booked_by TEXT
        )
    """)

    for seat_id in range(1, 31):
        conn.execute(
            "INSERT OR IGNORE INTO seats (id) VALUES (?)",
            (seat_id,)
        )

    conn.commit()
    conn.close()


# Generate QR codes
def generate_qr_codes():
    base_url = os.environ.get(
        "QR_BASE_URL",
        "http://127.0.0.1:5000"
    )

    for seat_id in range(1, 31):
        url = f"{base_url}/seat/{seat_id}"

        qr = qrcode.make(url)

        qr.save(
            f"{QR_FOLDER}/seat_{seat_id}.png"
        )


# Homepage
@app.route("/")
def home():
    conn = get_db()

    seats = conn.execute(
        "SELECT * FROM seats ORDER BY id"
    ).fetchall()

    conn.close()

    return render_template(
        "home.html",
        seats=seats
    )


# Individual seat page
@app.route("/seat/<int:seat_id>")
def seat_page(seat_id):
    conn = get_db()

    seat = conn.execute(
        "SELECT * FROM seats WHERE id = ?",
        (seat_id,)
    ).fetchone()

    conn.close()

    if seat is None:
        return "Seat not found", 404

    return render_template(
        "booking.html",
        seat=seat
    )


# Book a seat
@app.route("/book/<int:seat_id>", methods=["POST"])
def book_seat(seat_id):

    student_id = session.get("student_id")

    if not student_id:
        student_id = secrets.token_urlsafe(16)
        session["student_id"] = student_id

    conn = get_db()

    cursor = conn.execute("""
        UPDATE seats
        SET status = 'Occupied',
            booked_by = ?
        WHERE id = ?
        AND status = 'Available'
    """, (student_id, seat_id))

    success = cursor.rowcount == 1

    conn.commit()
    conn.close()

    if success:
        flash("Seat booked successfully!")
    else:
        flash("This seat is already occupied.")

    return redirect(
        url_for("seat_page", seat_id=seat_id)
    )


# Release a seat
@app.route("/release/<int:seat_id>", methods=["POST"])
def release_seat(seat_id):

    student_id = session.get("student_id")

    conn = get_db()

    cursor = conn.execute("""
        UPDATE seats
        SET status = 'Available',
            booked_by = NULL
        WHERE id = ?
        AND booked_by = ?
    """, (seat_id, student_id))

    success = cursor.rowcount == 1

    conn.commit()
    conn.close()

    if success:
        flash("Seat released successfully!")
    else:
        flash("You cannot release someone else's booking.")

    return redirect(
        url_for("seat_page", seat_id=seat_id)
    )


if __name__ == "__main__":

    initialize_database()
    generate_qr_codes()

    app.run(debug=True)
