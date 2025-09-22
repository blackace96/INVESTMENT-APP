from flask import Flask, render_template, request, redirect, url_for, g, flash, session
import sqlite3
import hashlib
from flask_mail import Mail, Message
import secrets
from datetime import datetime, timedelta
from mangum import Mangum  # For Vercel serverless

app = Flask(__name__)
app.secret_key = "my_super_secret_key_123"
DATABASE = "investments.db"

# ---------- DATABASE ----------
def get_db():
    db = getattr(g, "_database", None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, "_database", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    with open("schema.sql", "r") as f:
        db.executescript(f.read())
    db.commit()

# ---------- AUTH ----------
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form["email"]
        name = request.form["name"]
        password = hash_password(request.form["password"])
        db = get_db()
        existing = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash("Email already registered.", "danger")
            return redirect(url_for("signup"))
        db.execute("INSERT INTO users (email, name, password) VALUES (?, ?, ?)", (email, name, password))
        db.commit()
        flash("Signup successful! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("signup.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = hash_password(request.form["password"])
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if not user:
            flash("No account found with that email.", "danger")
            return redirect(url_for("login"))
        elif user["password"] != password:
            flash("Incorrect password. Please try again.", "danger")
            return redirect(url_for("login"))
        else:
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            flash("Logged in successfully!", "success")
            return redirect(url_for("show_investors"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully!", "success")
    return redirect(url_for("login"))

# ---------- MAIN PAGE ----------
@app.route("/")
def home():
    return render_template("index.html")

# ---------- INVESTOR ROUTES ----------
@app.route("/investors")
def show_investors():
    db = get_db()
    investors = db.execute("SELECT * FROM investors").fetchall()
    return render_template("investors.html", investors=investors)

@app.route("/investor/<int:investor_id>")
def investor_transactions(investor_id):
    db = get_db()
    investor = db.execute("SELECT * FROM investors WHERE id = ?", (investor_id,)).fetchone()
    transactions = db.execute("SELECT * FROM transactions WHERE investor_id = ? ORDER BY date", (investor_id,)).fetchall()
    total_capital = sum(t["amount"] for t in transactions if t["type"] == "Capital")
    total_profit = sum(t["amount"] for t in transactions if t["type"] == "Profit")
    total_withdrawal = sum(t["amount"] for t in transactions if t["type"] == "Withdrawal")
    balance = total_capital + total_profit - total_withdrawal
    return render_template(
        "transactions.html",
        investor=investor,
        transactions=transactions,
        total_capital=total_capital,
        total_profit=total_profit,
        total_withdrawal=total_withdrawal,
        balance=balance
    )

@app.route("/investor/<int:investor_id>/add", methods=["POST"])
def add_transaction(investor_id):
    db = get_db()
    db.execute(
        "INSERT INTO transactions (investor_id, date, type, amount) VALUES (?, ?, ?, ?)",
        (investor_id, request.form["date"], request.form["type"], request.form["amount"])
    )
    db.commit()
    return redirect(url_for("investor_transactions", investor_id=investor_id))

@app.route("/summary")
def summary():
    db = get_db()
    investors = db.execute("SELECT * FROM investors").fetchall()
    summary_list = []
    for investor in investors:
        transactions = db.execute(
            "SELECT * FROM transactions WHERE investor_id = ?", 
            (investor["id"],)
        ).fetchall()
        total_capital = sum(t["amount"] for t in transactions if t["type"] == "Capital")
        total_profit = sum(t["amount"] for t in transactions if t["type"] == "Profit")
        total_withdrawal = sum(t["amount"] for t in transactions if t["type"] == "Withdrawal")
        balance = total_capital + total_profit - total_withdrawal
        summary_list.append({
            "name": investor["name"],
            "total_capital": total_capital,
            "total_profit": total_profit,
            "total_withdrawal": total_withdrawal,
            "balance": balance
        })
    return render_template("summary.html", summary=summary_list)

@app.route("/investor/<int:investor_id>/clear", methods=["POST"])
def clear_transactions(investor_id):
    db = get_db()
    db.execute("DELETE FROM transactions WHERE investor_id = ?", (investor_id,))
    db.commit()
    return redirect(url_for("investor_transactions", investor_id=investor_id))

@app.route("/summary/clear", methods=["POST"])
def clear_summary():
    db = get_db()
    db.execute("DELETE FROM transactions")
    db.commit()
    flash("All investors' transactions cleared successfully!", "success")
    return redirect(url_for("summary"))

@app.route("/investor/<int:investor_id>/edit", methods=["GET", "POST"])
def edit_investor(investor_id):
    db = get_db()
    if request.method == "POST":
        new_name = request.form["name"]
        db.execute("UPDATE investors SET name = ? WHERE id = ?", (new_name, investor_id))
        db.commit()
        flash("Investor name updated successfully!", "success")
        return redirect(url_for("show_investors"))
    investor = db.execute("SELECT * FROM investors WHERE id = ?", (investor_id,)).fetchone()
    return render_template("edit_investor.html", investor=investor)

@app.route("/investor/add", methods=["GET", "POST"])
def add_investor():
    db = get_db()
    if request.method == "POST":
        name = request.form["name"]
        db.execute("INSERT INTO investors (name) VALUES (?)", (name,))
        db.commit()
        flash("New investor added successfully!", "success")
        return redirect(url_for("show_investors"))
    return render_template("add_investor.html")

@app.route("/change_password", methods=["POST"])
def change_password():
    if "user_id" not in session:
        flash("You must be logged in.", "danger")
        return redirect(url_for("login"))
    old_password = request.form["old_password"]
    new_password = request.form["new_password"]
    user_id = session["user_id"]
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if hash_password(old_password) != user["password"]:
        flash("Incorrect current password.", "danger")
        return redirect(url_for("settings"))
    db.execute("UPDATE users SET password = ? WHERE id = ?", (hash_password(new_password), user_id))
    db.commit()
    flash("Password updated successfully!", "success")
    return redirect(url_for("settings"))

@app.route("/delete_account", methods=["GET", "POST"])
def delete_account():
    if "user_id" not in session:
        flash("You must be logged in to delete your account.", "danger")
        return redirect(url_for("login"))
    db = get_db()
    user_id = session["user_id"]
    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if request.method == "POST":
        password_input = request.form["password"]
        password_hashed = hashlib.sha256(password_input.encode()).hexdigest()
        if password_hashed != user["password"]:
            flash("Incorrect password. Account not deleted.", "danger")
            return redirect(url_for("delete_account"))
        db.execute("DELETE FROM transactions WHERE investor_id IN (SELECT id FROM investors WHERE user_id = ?)", (user_id,))
        db.execute("DELETE FROM investors WHERE user_id = ?", (user_id,))
        db.execute("DELETE FROM users WHERE id = ?", (user_id,))
        db.commit()
        session.clear()
        flash("Your account and all related data have been deleted.", "success")
        return redirect(url_for("signup"))
    return render_template("delete_account.html", user=user)

@app.route("/settings", methods=["GET", "POST"])
def settings():
    if "user_id" not in session:
        flash("Please log in to access settings.", "danger")
        return redirect(url_for("login"))
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    if request.method == "POST":
        new_name = request.form["name"]
        new_email = request.form["email"]
        new_password = request.form.get("password")
        if new_password:
            hashed_pw = hashlib.sha256(new_password.encode()).hexdigest()
            db.execute("UPDATE users SET name = ?, email = ?, password = ? WHERE id = ?", (new_name, new_email, hashed_pw, session["user_id"]))
        else:
            db.execute("UPDATE users SET name = ?, email = ? WHERE id = ?", (new_name, new_email, session["user_id"]))
        db.commit()
        session["user_name"] = new_name
        flash("Account updated successfully!", "success")
        return redirect(url_for("settings"))
    return render_template("settings.html", user=user)

# ---------- EMAIL & PASSWORD RESET ----------
app.config.update(
    MAIL_SERVER='smtp.gmail.com',
    MAIL_PORT=587,
    MAIL_USE_TLS=True,
    MAIL_USE_SSL=False,
    MAIL_USERNAME='youremail@gmail.com',       # replace
    MAIL_PASSWORD='your_email_password',      # replace
    MAIL_DEFAULT_SENDER='youremail@gmail.com'
)

mail = Mail(app)
password_reset_tokens = {}  # token: {'user_id': id, 'expires': datetime }

@app.route("/reset_password_request", methods=["GET", "POST"])
def reset_password_request():
    if request.method == "POST":
        email = request.form["email"]
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user:
            token = secrets.token_urlsafe(16)
            password_reset_tokens[token] = {
                'user_id': user['id'],
                'expires': datetime.now() + timedelta(hours=1)
            }
            reset_link = url_for("reset_password", token=token, _external=True)
            msg = Message("Password Reset Request", recipients=[email])
            msg.body = f"Click the link to reset your password: {reset_link}"
            try:
                mail.send(msg)
            except Exception as e:
                flash(f"Failed to send email: {str(e)}", "danger")
                return redirect(url_for("login"))
            flash("Password reset link sent to your email.", "info")
        else:
            flash("No account found with that email.", "danger")
        return redirect(url_for("login"))
    return render_template("reset_password_request.html")

@app.route("/reset_password/<token>", methods=["GET", "POST"])
def reset_password(token):
    token_data = password_reset_tokens.get(token)
    if not token_data or token_data['expires'] < datetime.now():
        flash("Invalid or expired token.", "danger")
        return redirect(url_for("login"))
    if request.method == "POST":
        new_password = request.form["new_password"]
        hashed_pw = hashlib.sha256(new_password.encode()).hexdigest()
        db = get_db()
        db.execute("UPDATE users SET password = ? WHERE id = ?", (hashed_pw, token_data['user_id']))
        db.commit()
        del password_reset_tokens[token]
        flash("Password reset successful! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("reset_password.html", token=token)

# ---------- SERVERLESS HANDLER FOR VERCEL ----------
handler = Mangum(app)

# ---------- LOCAL TESTING ----------
if __name__ == "__main__":
    app.run(debug=True)
