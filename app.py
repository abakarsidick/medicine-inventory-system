import csv
import io
import sqlite3
from datetime import datetime, date
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, Response)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "change-this-secret-key"

EXPIRY_WARNING_DAYS = 30


def get_db():
    connection = sqlite3.connect("database.db")
    connection.row_factory = sqlite3.Row
    return connection


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def analyse_medicine(row):
    """Adds low-stock and expiry information to one medicine."""
    medicine = dict(row)
    days_left = (date.fromisoformat(medicine["expiry_date"]) - date.today()).days

    medicine["days_left"] = days_left
    medicine["is_expired"] = days_left < 0
    medicine["is_expiring"] = 0 <= days_left <= EXPIRY_WARNING_DAYS
    medicine["is_low"] = medicine["quantity"] <= medicine["minimum_stock"]
    return medicine


def all_analysed_medicines():
    db = get_db()
    rows = db.execute("SELECT * FROM medicines ORDER BY name").fetchall()
    db.close()
    return [analyse_medicine(r) for r in rows]


def status_text(m):
    parts = []
    if m["is_expired"]:
        parts.append("Expired")
    if m["is_expiring"]:
        parts.append("Expiring soon")
    if m["is_low"]:
        parts.append("Low stock")
    return ", ".join(parts) if parts else "OK"


@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# ---------- Login and accounts ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE username = ?", (username,)
        ).fetchone()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["full_name"] = user["full_name"]
            return redirect(url_for("dashboard"))

        flash("Wrong username or password", "error")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
@login_required
def register():
    if request.method == "POST":
        full_name = request.form["full_name"].strip()
        username = request.form["username"].strip()
        password = request.form["password"]

        if not full_name or not username or len(password) < 6:
            flash("Fill all fields. Password must have at least 6 characters.", "error")
            return render_template("register.html")

        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password_hash, full_name) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), full_name),
            )
            db.commit()
            flash("New staff account created", "success")
            return redirect(url_for("dashboard"))
        except sqlite3.IntegrityError:
            flash("That username already exists", "error")
        finally:
            db.close()

    return render_template("register.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- Dashboard with alerts ----------

@app.route("/dashboard")
@login_required
def dashboard():
    medicines_list = all_analysed_medicines()

    low_stock = [m for m in medicines_list if m["is_low"]]
    expiring = [m for m in medicines_list if m["is_expiring"]]
    expired = [m for m in medicines_list if m["is_expired"]]

    return render_template(
        "dashboard.html",
        total=len(medicines_list),
        low_stock=low_stock,
        expiring=expiring,
        expired=expired,
        warning_days=EXPIRY_WARNING_DAYS,
    )


# ---------- Medicines ----------

def read_medicine_form():
    name = request.form["name"].strip()
    category = request.form["category"].strip()
    batch_number = request.form["batch_number"].strip()
    expiry_date = request.form["expiry_date"]

    try:
        quantity = int(request.form["quantity"])
        minimum_stock = int(request.form["minimum_stock"])
    except ValueError:
        return None

    if not name or not expiry_date or quantity < 0 or minimum_stock < 0:
        return None

    return (name, category, batch_number, quantity, minimum_stock, expiry_date)


@app.route("/medicines")
@login_required
def medicines():
    search = request.args.get("search", "").strip().lower()
    items = all_analysed_medicines()
    if search:
        items = [
            m for m in items
            if search in m["name"].lower() or search in (m["category"] or "").lower()
        ]
    return render_template("medicines.html", medicines=items, search=search)


@app.route("/medicines/add", methods=["GET", "POST"])
@login_required
def add_medicine():
    if request.method == "POST":
        data = read_medicine_form()
        if data is None:
            flash("Check the form: name and expiry date are required, numbers cannot be negative.", "error")
            return render_template("medicine_form.html", medicine=None)

        db = get_db()
        db.execute(
            """INSERT INTO medicines
               (name, category, batch_number, quantity, minimum_stock, expiry_date)
               VALUES (?, ?, ?, ?, ?, ?)""",
            data,
        )
        db.commit()
        db.close()
        flash("Medicine added", "success")
        return redirect(url_for("medicines"))

    return render_template("medicine_form.html", medicine=None)


@app.route("/medicines/<int:medicine_id>/edit", methods=["GET", "POST"])
@login_required
def edit_medicine(medicine_id):
    db = get_db()
    medicine = db.execute(
        "SELECT * FROM medicines WHERE id = ?", (medicine_id,)
    ).fetchone()

    if medicine is None:
        db.close()
        flash("Medicine not found", "error")
        return redirect(url_for("medicines"))

    if request.method == "POST":
        data = read_medicine_form()
        if data is None:
            db.close()
            flash("Check the form: name and expiry date are required, numbers cannot be negative.", "error")
            return render_template("medicine_form.html", medicine=medicine)

        db.execute(
            """UPDATE medicines
               SET name = ?, category = ?, batch_number = ?,
                   quantity = ?, minimum_stock = ?, expiry_date = ?
               WHERE id = ?""",
            data + (medicine_id,),
        )
        db.commit()
        db.close()
        flash("Medicine updated", "success")
        return redirect(url_for("medicines"))

    db.close()
    return render_template("medicine_form.html", medicine=medicine)


@app.route("/medicines/<int:medicine_id>/delete", methods=["POST"])
@login_required
def delete_medicine(medicine_id):
    db = get_db()
    db.execute("DELETE FROM transactions WHERE medicine_id = ?", (medicine_id,))
    db.execute("DELETE FROM medicines WHERE id = ?", (medicine_id,))
    db.commit()
    db.close()
    flash("Medicine deleted", "success")
    return redirect(url_for("medicines"))


# ---------- Stock in and stock out ----------

@app.route("/stock", methods=["GET", "POST"])
@login_required
def stock():
    db = get_db()

    if request.method == "POST":
        transaction_type = request.form.get("transaction_type")
        try:
            medicine_id = int(request.form["medicine_id"])
            quantity = int(request.form["quantity"])
        except (ValueError, KeyError):
            medicine_id = 0
            quantity = 0

        medicine = db.execute(
            "SELECT * FROM medicines WHERE id = ?", (medicine_id,)
        ).fetchone()

        if medicine is None or quantity <= 0 or transaction_type not in ("IN", "OUT"):
            flash("Choose a medicine and enter a quantity above zero.", "error")
        elif transaction_type == "OUT" and quantity > medicine["quantity"]:
            flash(f"Not enough stock. Only {medicine['quantity']} available.", "error")
        else:
            change = quantity if transaction_type == "IN" else -quantity
            db.execute(
                "UPDATE medicines SET quantity = quantity + ? WHERE id = ?",
                (change, medicine_id),
            )
            db.execute(
                """INSERT INTO transactions
                   (medicine_id, transaction_type, quantity, transaction_date, performed_by)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    medicine_id,
                    transaction_type,
                    quantity,
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    session["full_name"],
                ),
            )
            db.commit()
            db.close()
            action = "received" if transaction_type == "IN" else "dispensed"
            flash(f"{quantity} units of {medicine['name']} {action}", "success")
            return redirect(url_for("stock"))

    all_medicines = db.execute("SELECT * FROM medicines ORDER BY name").fetchall()
    db.close()
    return render_template("stock.html", medicines=all_medicines)


@app.route("/transactions")
@login_required
def transactions():
    db = get_db()
    rows = db.execute(
        """SELECT t.*, m.name AS medicine_name
           FROM transactions t
           JOIN medicines m ON m.id = t.medicine_id
           ORDER BY t.id DESC"""
    ).fetchall()
    db.close()
    return render_template("transactions.html", transactions=rows)


# ---------- Reports ----------

@app.route("/reports")
@login_required
def reports():
    medicines_list = all_analysed_medicines()
    for m in medicines_list:
        m["status"] = status_text(m)

    db = get_db()
    received = db.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM transactions WHERE transaction_type = 'IN'"
    ).fetchone()[0]
    dispensed = db.execute(
        "SELECT COALESCE(SUM(quantity), 0) FROM transactions WHERE transaction_type = 'OUT'"
    ).fetchone()[0]
    db.close()

    return render_template(
        "reports.html",
        medicines=medicines_list,
        total=len(medicines_list),
        total_units=sum(m["quantity"] for m in medicines_list),
        low_count=sum(1 for m in medicines_list if m["is_low"]),
        expiring_count=sum(1 for m in medicines_list if m["is_expiring"]),
        expired_count=sum(1 for m in medicines_list if m["is_expired"]),
        received=received,
        dispensed=dispensed,
        generated=datetime.now().strftime("%Y-%m-%d %H:%M"),
    )


@app.route("/reports/download")
@login_required
def download_report():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Name", "Category", "Batch", "Quantity",
                     "Minimum stock", "Expiry date", "Status"])
    for m in all_analysed_medicines():
        writer.writerow([m["name"], m["category"], m["batch_number"],
                         m["quantity"], m["minimum_stock"],
                         m["expiry_date"], status_text(m)])

    filename = f"inventory_report_{date.today().isoformat()}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


if __name__ == "__main__":
    app.run(debug=True)