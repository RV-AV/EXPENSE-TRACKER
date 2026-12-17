
from flask import (
    Flask,
    send_from_directory,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify
)

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from models import (
    db,
    User,
    Group,
    GroupMember,
    Transaction,
    TransactionSplit,
    PasswordResetOTP,
    Budget,
    SavingsGoal,
    Settlement,
    SettlementProof
)

import os
import re
import secrets
import smtplib
import uuid

from email.message import EmailMessage
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from decimal import Decimal, InvalidOperation
from werkzeug.utils import secure_filename
from flask import send_from_directory
from io import BytesIO
from PIL import Image
from pypdf import PdfReader
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
# -----------------------------
# Load Environment Variables
# -----------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BACKEND_DIR, ".env"))


# -----------------------------
# Flask Application
# -----------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY is missing. Please configure it in your .env file.")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
# Maximum request size: 6 MB
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///expense_tracker.db"

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# CSRF Protection
csrf = CSRFProtect(app)

# Rate Limiting
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[]
)


# Connect Database
db.init_app(app)


# -----------------------------
# Flask Login Configuration
# -----------------------------

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "login"

login_manager.login_message = None


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))

    except (ValueError, TypeError):
        return None


# -----------------------------
# Gmail OTP Email Function
# -----------------------------

def send_otp_email(receiver_email, otp):

    sender_email = os.getenv("MAIL_USERNAME")
    sender_password = os.getenv("MAIL_PASSWORD")

    if not sender_email or not sender_password:
        raise RuntimeError("Gmail credentials are not configured.")

    message = EmailMessage()

    message["From"] = f"Expense Tracker <{sender_email}>"

    message["To"] = receiver_email

    message["Subject"] = "Expense Tracker - Password Reset OTP"

    message.set_content(
        f"""
Hello,

We received a request to reset your Expense Tracker password.

Your OTP is: {otp}

This OTP is valid for 5 minutes.

Do not share this OTP with anyone.

If you did not request a password reset, you can ignore this email.

Thank you,
Expense Tracker Team
"""
    )

    with smtplib.SMTP("smtp.gmail.com", 587, timeout=20) as server:

        server.starttls()

        server.login(sender_email, sender_password)

        server.send_message(message)


# -----------------------------
# Dashboard Page
# -----------------------------

@app.route("/")
@login_required
def home():
    return render_template("dashboard.html")


# -----------------------------
# Transactions Page
# -----------------------------

@app.route("/transactions")
@login_required
def transactions_page():
    return render_template("transactions.html")


# -----------------------------
# Budgets Page
# -----------------------------

@app.route("/budgets")
@login_required
def budgets_page():
    return render_template("budgets.html")


# -----------------------------
# Savings Goals Page
# -----------------------------

@app.route("/savings-goals")
@login_required
def savings_goals_page():
    return render_template("savings_goals.html")


# -----------------------------
# Reports Page
# -----------------------------

@app.route("/reports")
@login_required
def reports_page():
    return render_template("reports.html")



# -----------------------------
# Settings Main Page
# -----------------------------

@app.route("/settings")
@login_required
def settings_page():
    return render_template("settings.html")


# -----------------------------
# Account / Profile Page
# -----------------------------

@app.route("/settings/account", methods=["GET", "POST"])
@login_required
def account_page():

    message = None
    message_type = None

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()

        if not full_name or not username or not email:
            message = "Please fill in all required fields."
            message_type = "error"

        elif not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):
            message = "Username must be 3-30 characters and contain only letters, numbers or underscores."
            message_type = "error"

        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            message = "Please enter a valid email address."
            message_type = "error"

        else:
            existing_username = User.query.filter(
                db.func.lower(User.username) == username.lower(),
                User.id != current_user.id
            ).first()

            existing_email = User.query.filter(
                db.func.lower(User.email) == email,
                User.id != current_user.id
            ).first()

            if existing_username:
                message = "This username is already taken."
                message_type = "error"

            elif existing_email:
                message = "This email is already registered."
                message_type = "error"

            else:
                current_user.full_name = full_name
                current_user.username = username
                current_user.email = email
                current_user.phone = phone or None

                try:
                    db.session.commit()
                    message = "Profile updated successfully!"
                    message_type = "success"

                except Exception:
                    db.session.rollback()
                    app.logger.exception("Profile update failed.")
                    message = "Unable to update profile. Please try again."
                    message_type = "error"

    return render_template(
        "account.html",
        message=message,
        message_type=message_type
    )



# -----------------------------
# Security / Change Password
# -----------------------------

@app.route("/settings/security", methods=["GET", "POST"])
@login_required
def security_page():

    message = None
    message_type = None

    if request.method == "POST":

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Verify current password
        if not check_password_hash(
            current_user.password_hash,
            current_password
        ):
            message = "Your current password is incorrect."
            message_type = "error"

        # Check new password length
        elif len(new_password) < 8:
            message = "New password must contain at least 8 characters."
            message_type = "error"

        # Check password confirmation
        elif new_password != confirm_password:
            message = "New passwords do not match."
            message_type = "error"

        # Prevent using the same password
        elif check_password_hash(
            current_user.password_hash,
            new_password
        ):
            message = "Your new password must be different from your current password."
            message_type = "error"

        else:
            current_user.password_hash = generate_password_hash(
                new_password
            )

            try:
                db.session.commit()
                message = "Password changed successfully!"
                message_type = "success"

            except Exception:
                db.session.rollback()
                app.logger.exception("Password update failed.")
                message = "Unable to change password. Please try again."
                message_type = "error"

    return render_template(
        "security.html",
        message=message,
        message_type=message_type
    )


# -----------------------------
# CSS
# -----------------------------

@app.route("/style.css")
def css():

    return send_from_directory(BASE_DIR, "style.css")


# -----------------------------
# JavaScript
# -----------------------------

@app.route("/script.js")
def javascript():

    script_path = os.path.join(BASE_DIR, "script.js")

    print("JavaScript path:", script_path)
    print("JavaScript exists:", os.path.isfile(script_path))

    return send_from_directory(
        BASE_DIR,
        "script.js",
        mimetype="application/javascript"
    )

# -----------------------------
# User Registration
# -----------------------------

@app.route("/register", methods=["GET", "POST"])
def register():


    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()

        username = request.form.get("username", "").strip()

        email = request.form.get("email", "").strip().lower()

        phone = request.form.get("phone", "").strip()

        password = request.form.get("password", "")

        confirm_password = request.form.get("confirm_password", "")

        # Check required fields
        if not full_name or not username or not email or not password:

            flash("Please fill in all required fields.")

            return redirect(url_for("register"))

        # Validate username
        if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", username):

            flash(
                "Username must be 3-30 characters and contain only letters, numbers or underscores."
            )

            return redirect(url_for("register"))

        # Validate email
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):

            flash("Please enter a valid email address.")

            return redirect(url_for("register"))

        # Validate password
        if len(password) < 8:

            flash("Password must contain at least 8 characters.")

            return redirect(url_for("register"))

        # Confirm password
        if password != confirm_password:

            flash("Passwords do not match.")

            return redirect(url_for("register"))

        # Check unique username
        existing_username = User.query.filter(
            db.func.lower(User.username) == username.lower()
        ).first()

        if existing_username:

            flash("This username is already taken.")

            return redirect(url_for("register"))

        # Check unique email
        existing_email = User.query.filter(
            db.func.lower(User.email) == email
        ).first()

        if existing_email:

            flash("This email is already registered.")

            return redirect(url_for("register"))

        # Hash password
        hashed_password = generate_password_hash(password)

        # Create user
        new_user = User(
            full_name=full_name,
            username=username,
            email=email,
            phone=phone or None,
            password_hash=hashed_password
        )

        try:

            db.session.add(new_user)

            db.session.commit()

        except Exception:

            db.session.rollback()

            flash("Unable to create account. Please try again.")

            return redirect(url_for("register"))

        flash("Account created successfully! Please log in.")

        return redirect(url_for("login"))

    return render_template("register.html")


# -----------------------------
# User Login
# -----------------------------

@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"])
def login():

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    if request.method == "POST":

        login_id = request.form.get("login_id", "").strip()

        password = request.form.get("password", "")

        # Find user by username OR email
        user = User.query.filter(
            db.or_(
                db.func.lower(User.username) == login_id.lower(),
                db.func.lower(User.email) == login_id.lower()
            )
        ).first()

        # Verify password
        if user and check_password_hash(user.password_hash, password):

            session.clear()
            login_user(user)

            return redirect(url_for("home"))

        flash("Invalid username/email or password.")

    return render_template("login.html")



# -----------------------------
# Forgot Password
# -----------------------------

@app.route("/forgot-password", methods=["GET", "POST"])
@limiter.limit("3 per 15 minutes", methods=["POST"])
def forgot_password():

    if current_user.is_authenticated:
        return redirect(url_for("home"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        # Clear previous reset challenge
        session.pop("password_reset_otp_id", None)
        session.pop("password_reset_verified_id", None)

        # Find registered user
        user = User.query.filter(
            db.func.lower(User.email) == email
        ).first()

        if user:

            # Invalidate previous unused OTPs
            PasswordResetOTP.query.filter_by(
                user_id=user.id,
                used=False
            ).update({"used": True})

            # Generate six-digit OTP
            otp = f"{secrets.randbelow(1000000):06d}"

            # Hash OTP
            otp_hash = generate_password_hash(otp)

            # OTP expires after five minutes
            expiry_time = (
                datetime.now(timezone.utc).replace(tzinfo=None)
                + timedelta(minutes=5)
            )

            reset_record = PasswordResetOTP(
                user_id=user.id,
                otp_hash=otp_hash,
                expires_at=expiry_time,
                attempts=0,
                verified=False,
                used=False
            )

            reset_record_id = None

            try:
                db.session.add(reset_record)
                db.session.commit()

                reset_record_id = reset_record.id

                # Send OTP email
                send_otp_email(user.email, otp)

                # Store challenge ID
                session["password_reset_otp_id"] = reset_record.id

            except Exception:

                db.session.rollback()

                # Invalidate OTP if email delivery failed
                if reset_record_id:

                    try:
                        failed_record = db.session.get(
                            PasswordResetOTP,
                            reset_record_id
                        )

                        if failed_record:
                            failed_record.used = True
                            db.session.commit()

                    except Exception:
                        db.session.rollback()

                app.logger.exception(
                    "Password reset OTP processing failed."
                )

        # Same visible response for all email addresses
        flash(
            "If an account exists with that email, an OTP has been sent. "
            "Please check your inbox."
        )

        return redirect(url_for("verify_otp"))

    return render_template("forgot_password.html")


# -----------------------------
# Verify OTP
# -----------------------------

@app.route("/verify-otp", methods=["GET", "POST"])
@limiter.limit("5 per 5 minutes", methods=["POST"])
def verify_otp():

        # Clear old flash messages from the browser session

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    otp_id = session.get("password_reset_otp_id")

    reset_record = None

    if otp_id:

        reset_record = db.session.get(PasswordResetOTP, otp_id)

    if request.method == "POST":

        if not reset_record or reset_record.used:

            flash("Invalid or expired OTP request.")

            return redirect(url_for("forgot_password"))

        # Check expiration
        if datetime.now(timezone.utc).replace(tzinfo=None) > reset_record.expires_at:

            reset_record.used = True

            db.session.commit()

            session.pop("password_reset_otp_id", None)

            flash("Your OTP has expired. Please request a new one.")

            return redirect(url_for("forgot_password"))

        # Check whether already verified
        if reset_record.verified:

            session["password_reset_verified_id"] = reset_record.id

            return redirect(url_for("reset_password"))

        # Limit incorrect attempts
        if reset_record.attempts >= 5:

            reset_record.used = True

            db.session.commit()

            session.pop("password_reset_otp_id", None)

            flash("Too many incorrect attempts. Please request a new OTP.")

            return redirect(url_for("forgot_password"))

        entered_otp = request.form.get("otp", "").strip()

        # Verify OTP
        if (
            len(entered_otp) == 6
            and entered_otp.isdigit()
            and check_password_hash(reset_record.otp_hash, entered_otp)
        ):

            reset_record.verified = True

            db.session.commit()

            session["password_reset_verified_id"] = reset_record.id

            return redirect(url_for("reset_password"))

        # Incorrect OTP
        reset_record.attempts += 1

        if reset_record.attempts >= 5:

            reset_record.used = True

            db.session.commit()

            session.pop("password_reset_otp_id", None)

            flash("Too many incorrect attempts. Please request a new OTP.")

            return redirect(url_for("forgot_password"))

        db.session.commit()

        remaining_attempts = 5 - reset_record.attempts

        flash(
            f"Incorrect OTP. You have {remaining_attempts} attempts remaining."
        )

    return render_template("verify_otp.html")


# -----------------------------
# Reset Password
# -----------------------------

@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():

    if current_user.is_authenticated:

        return redirect(url_for("home"))

    verified_id = session.get("password_reset_verified_id")

    if not verified_id:

        flash("Please verify your OTP first.")

        return redirect(url_for("forgot_password"))

    reset_record = db.session.get(PasswordResetOTP, verified_id)

    if (
        not reset_record
        or reset_record.used
        or not reset_record.verified
        or datetime.now(timezone.utc).replace(tzinfo=None) > reset_record.expires_at
    ):

        session.pop("password_reset_otp_id", None)

        session.pop("password_reset_verified_id", None)

        flash("Your password reset session has expired. Please request a new OTP.")

        return redirect(url_for("forgot_password"))

    if request.method == "POST":

        password = request.form.get("password", "")

        confirm_password = request.form.get("confirm_password", "")

        # Check password length
        if len(password) < 8:

            flash("Password must contain at least 8 characters.")

            return render_template("reset_password.html")

        # Check password confirmation
        if password != confirm_password:

            flash("Passwords do not match.")

            return render_template("reset_password.html")

        # Find user
        user = db.session.get(User, reset_record.user_id)

        if not user:

            flash("Unable to reset password. Please try again.")

            return redirect(url_for("forgot_password"))

        # Update password securely
        user.password_hash = generate_password_hash(password)

        # Mark this OTP as used
        reset_record.used = True

        # Invalidate all other reset OTPs for this user
        PasswordResetOTP.query.filter(
            PasswordResetOTP.user_id == user.id,
            PasswordResetOTP.id != reset_record.id
        ).update({"used": True})

        db.session.commit()

        # Clear reset session
        session.pop("password_reset_otp_id", None)

        session.pop("password_reset_verified_id", None)

        flash("Your password has been reset successfully. Please log in.")

        return redirect(url_for("login"))

    return render_template("reset_password.html")



# -----------------------------
# Personal Transactions API
# -----------------------------

@app.route("/api/transactions", methods=["GET", "POST"])
@login_required
def transactions_api():

    # GET: Fetch logged-in user's personal transactions
    if request.method == "GET":

        records = Transaction.query.filter_by(
            user_id=current_user.id,
            group_id=None
        ).order_by(Transaction.date.desc()).all()

        transaction_data = []

        for record in records:
            transaction_data.append({
                "id": record.id,
                "name": record.description or record.category,
                "category": record.category,
                "type": record.transaction_type,
                "amount": float(record.amount),
                "date": record.date.strftime("%Y-%m-%d")
            })

        return jsonify({
            "success": True,
            "transactions": transaction_data
        })

    # POST: Add a new personal transaction
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "")).strip()
    transaction_type = str(data.get("type", "")).strip().lower()
    amount_value = data.get("amount")
    transaction_date = str(data.get("date", "")).strip()

    if not name or not category or amount_value is None or not transaction_date:
        return jsonify({
            "success": False,
            "message": "Please fill in all transaction fields."
        }), 400

    if transaction_type not in ["income", "expense"]:
        return jsonify({
            "success": False,
            "message": "Invalid transaction type."
        }), 400

    try:
        amount = Decimal(str(amount_value))

        if (
            not amount.is_finite()
            or amount <= 0
            or amount > Decimal("9999999999.99")
        ):
            raise InvalidOperation

        amount = amount.quantize(Decimal("0.01"))

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Please enter a valid positive amount."
        }), 400

    try:
        parsed_date = datetime.strptime(
            transaction_date,
            "%Y-%m-%d"
        )

    except ValueError:
        return jsonify({
            "success": False,
            "message": "Please enter a valid date."
        }), 400

    new_transaction = Transaction(
        amount=amount,
        category=category,
        transaction_type=transaction_type,
        description=name,
        date=parsed_date,
        user_id=current_user.id,
        group_id=None,
        created_by=current_user.id
    )

    try:
        db.session.add(new_transaction)
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Unable to save transaction.")

        return jsonify({
            "success": False,
            "message": "Unable to save transaction. Please try again."
        }), 500

    return jsonify({
        "success": True,
        "message": "Transaction added successfully!",
        "transaction": {
            "id": new_transaction.id,
            "name": new_transaction.description,
            "category": new_transaction.category,
            "type": new_transaction.transaction_type,
            "amount": float(new_transaction.amount),
            "date": new_transaction.date.strftime("%Y-%m-%d")
        }
    }), 201


# -----------------------------
# Edit Personal Transaction
# -----------------------------

@app.route("/api/transactions/<int:transaction_id>", methods=["PUT"])
@login_required
def edit_transaction(transaction_id):

    transaction = Transaction.query.filter_by(
        id=transaction_id,
        user_id=current_user.id,
        group_id=None
    ).first()

    if not transaction:
        return jsonify({
            "success": False,
            "message": "Transaction not found."
        }), 404

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "")).strip()
    transaction_type = str(data.get("type", "")).strip().lower()
    amount_value = data.get("amount")
    transaction_date = str(data.get("date", "")).strip()

    if not name or not category or not amount_value or not transaction_date:
        return jsonify({
            "success": False,
            "message": "Please fill in all transaction fields."
        }), 400

    if transaction_type not in ["income", "expense"]:
        return jsonify({
            "success": False,
            "message": "Invalid transaction type."
        }), 400

    try:
        amount = Decimal(str(amount_value))

        if (
            not amount.is_finite()
            or amount <= 0
            or amount > Decimal("9999999999.99")
        ):
            raise InvalidOperation

        amount = amount.quantize(Decimal("0.01"))

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Enter a valid positive amount."
        }), 400

    try:
        parsed_date = datetime.strptime(
            transaction_date,
            "%Y-%m-%d"
        )

    except ValueError:
        return jsonify({
            "success": False,
            "message": "Enter a valid date."
        }), 400

    transaction.description = name
    transaction.category = category
    transaction.transaction_type = transaction_type
    transaction.amount = amount
    transaction.date = parsed_date

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Transaction update failed.")

        return jsonify({
            "success": False,
            "message": "Unable to update transaction."
        }), 500

    return jsonify({
        "success": True,
        "message": "Transaction updated successfully."
    })


# -----------------------------
# Delete Personal Transaction
# -----------------------------

@app.route("/api/transactions/<int:transaction_id>", methods=["DELETE"])
@login_required
def delete_transaction(transaction_id):

    transaction = Transaction.query.filter_by(
        id=transaction_id,
        user_id=current_user.id,
        group_id=None
    ).first()

    if not transaction:
        return jsonify({
            "success": False,
            "message": "Transaction not found."
        }), 404

    try:
        db.session.delete(transaction)
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Transaction deletion failed.")

        return jsonify({
            "success": False,
            "message": "Unable to delete transaction."
        }), 500

    return jsonify({
        "success": True,
        "message": "Transaction deleted successfully."
    })

# -----------------------------
# Dashboard Summary API
# -----------------------------

@app.route("/api/dashboard-summary", methods=["GET"])
@login_required
def dashboard_summary():

    records = Transaction.query.filter_by(
        user_id=current_user.id,
        group_id=None
    ).all()

    total_income = sum(
        (record.amount for record in records
         if record.transaction_type == "income"),
        Decimal("0.00")
    )

    total_expense = sum(
        (record.amount for record in records
         if record.transaction_type == "expense"),
        Decimal("0.00")
    )

    balance = total_income - total_expense

    return jsonify({
        "success": True,
        "total_income": float(total_income),
        "total_expense": float(total_expense),
        "balance": float(balance)
    })



# -----------------------------
# User Logout
# -----------------------------

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out successfully.")

    return redirect(url_for("login"))


# -----------------------------
# Budget API
# -----------------------------

@app.route("/api/budgets", methods=["GET", "POST"])
@login_required
def budgets_api():

    if request.method == "GET":

        try:
            month = int(request.args.get("month", datetime.now().month))
            year = int(request.args.get("year", datetime.now().year))
        except (ValueError, TypeError):
            return jsonify({
                "success": False,
                "message": "Invalid month or year."
            }), 400

        if month < 1 or month > 12 or year < 2000 or year > 2100:
            return jsonify({
                "success": False,
                "message": "Invalid month or year."
            }), 400

        budgets = Budget.query.filter_by(
            user_id=current_user.id,
            month=month,
            year=year
        ).all()

        budget_data = []

        total_budget = Decimal("0.00")
        total_spent = Decimal("0.00")

        start_date = datetime(year, month, 1)

        if month == 12:
            end_date = datetime(year + 1, 1, 1)
        else:
            end_date = datetime(year, month + 1, 1)

        for budget in budgets:

            spent = db.session.query(
                db.func.coalesce(
                    db.func.sum(Transaction.amount), 0
                )
            ).filter(
                Transaction.user_id == current_user.id,
                Transaction.group_id.is_(None),
                Transaction.transaction_type == "expense",
                db.func.lower(
                    db.func.trim(Transaction.category)
                    ) == budget.category.strip().lower(),
                    Transaction.date >= start_date,
                    Transaction.date < end_date
                    ).scalar()

            spent = Decimal(str(spent))
            remaining = budget.amount - spent

            total_budget += budget.amount
            total_spent += spent

            budget_data.append({
                "id": budget.id,
                "category": budget.category,
                "amount": float(budget.amount),
                "spent": float(spent),
                "remaining": float(remaining),
                "percentage": min(
                    100,
                    float(spent / budget.amount * 100)
                )
            })

        return jsonify({
            "success": True,
            "budgets": budget_data,
            "total_budget": float(total_budget),
            "total_spent": float(total_spent),
            "remaining_budget": float(total_budget - total_spent)
        })

    # POST: Create a new budget

    data = request.get_json(silent=True) or {}

    category = str(data.get("category", "")).strip()

    try:
        amount = Decimal(str(data.get("amount", "")))
        month = int(data.get("month"))
        year = int(data.get("year"))

        if (
            not amount.is_finite()
            or amount <= 0
            or amount > Decimal("9999999999.99")
        ):
            raise ValueError

        amount = amount.quantize(Decimal("0.01"))

    except (ValueError, TypeError, InvalidOperation):
        return jsonify({
            "success": False,
            "message": "Enter a valid amount, month and year."
        }), 400

    if not category:
        return jsonify({
            "success": False,
            "message": "Please enter a category."
        }), 400

    if month < 1 or month > 12 or year < 2000 or year > 2100:
        return jsonify({
            "success": False,
            "message": "Invalid month or year."
        }), 400

    existing = Budget.query.filter_by(
        user_id=current_user.id,
        category=category,
        month=month,
        year=year
    ).first()

    if existing:
        return jsonify({
            "success": False,
            "message": "A budget for this category and month already exists."
        }), 409

    new_budget = Budget(
        user_id=current_user.id,
        category=category,
        amount=amount,
        month=month,
        year=year
    )

    try:
        db.session.add(new_budget)
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Budget creation failed.")

        return jsonify({
            "success": False,
            "message": "Unable to create budget."
        }), 500

    return jsonify({
        "success": True,
        "message": "Budget created successfully."
    }), 201


# -----------------------------
# Delete Budget
# -----------------------------

@app.route("/api/budgets/<int:budget_id>", methods=["DELETE"])
@login_required
def delete_budget(budget_id):

    budget = Budget.query.filter_by(
        id=budget_id,
        user_id=current_user.id
    ).first()

    if not budget:
        return jsonify({
            "success": False,
            "message": "Budget not found."
        }), 404

    try:
        db.session.delete(budget)
        db.session.commit()

    except Exception:
        db.session.rollback()
        return jsonify({
            "success": False,
            "message": "Unable to delete budget."
        }), 500

    return jsonify({
        "success": True,
        "message": "Budget deleted successfully."
    })



# =========================================
# DASHBOARD MONTHLY CHART API
# =========================================

@app.route("/api/monthly-summary")
@login_required
def monthly_summary():

    from sqlalchemy import extract

    current_year = datetime.now().year

    records = Transaction.query.filter(
        Transaction.user_id == current_user.id,
        Transaction.group_id.is_(None),
        extract("year", Transaction.date) == current_year
    ).all()

    monthly_data = []

    for month in range(1, 13):

        income = sum(
            (r.amount for r in records
             if r.date.month == month and r.transaction_type == "income"),
            Decimal("0.00")
        )

        expense = sum(
            (r.amount for r in records
             if r.date.month == month and r.transaction_type == "expense"),
            Decimal("0.00")
        )

        monthly_data.append({
            "month": month,
            "income": float(income),
            "expense": float(expense)
        })

    return jsonify({
        "success": True,
        "monthly_data": monthly_data
    })


# =========================================
# DASHBOARD CATEGORY BREAKDOWN API
# =========================================

@app.route("/api/category-summary")
@login_required
def category_summary():

    records = Transaction.query.filter_by(
        user_id=current_user.id,
        group_id=None,
        transaction_type="expense"
    ).all()

    category_totals = {}

    for record in records:

        category = record.category.strip()

        category_totals[category] = (
            category_totals.get(category, Decimal("0.00"))
            + record.amount
        )

    return jsonify({
        "success": True,
        "categories": [
            {
                "category": category,
                "amount": float(amount)
            }
            for category, amount in category_totals.items()
        ]
    })



# =========================================
# REPORTS API
# =========================================

@app.route("/api/reports", methods=["GET"])
@login_required
def get_reports():

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    if not start_date or not end_date:
        return jsonify({
            "success": False,
            "message": "Please select both dates."
        }), 400

    try:
        start = datetime.strptime(
            start_date, "%Y-%m-%d"
        ).date()

        end = datetime.strptime(
            end_date, "%Y-%m-%d"
        ).date()

    except ValueError:
        return jsonify({
            "success": False,
            "message": "Invalid date format."
        }), 400

    if start > end:
        return jsonify({
            "success": False,
            "message": "Start date cannot be after end date."
        }), 400

    # Convert dates to datetime boundaries
    start_datetime = datetime.combine(
        start, datetime.min.time()
    )

    end_datetime = datetime.combine(
        end + timedelta(days=1),
        datetime.min.time()
    )

    # Fetch logged-in user's transactions
    transactions = Transaction.query.filter(
        Transaction.user_id == current_user.id,
        Transaction.group_id.is_(None),
        Transaction.date >= start_datetime,
        Transaction.date < end_datetime
    ).order_by(
        Transaction.date.desc()
    ).all()

    # Calculate totals
    total_income = Decimal("0.00")
    total_expense = Decimal("0.00")

    categories = {}
    transaction_data = []

    for transaction in transactions:

        amount = Decimal(str(transaction.amount))

        if transaction.transaction_type == "income":
            total_income += amount

        elif transaction.transaction_type == "expense":
            total_expense += amount

            category = (transaction.category or "Uncategorized").strip()

            categories[category] = (
                categories.get(category, Decimal("0.00"))
                + amount
            )

        transaction_data.append({
            "name": transaction.description or "",
            "category": transaction.category or "",
            "type": transaction.transaction_type,
            "date": transaction.date.strftime("%Y-%m-%d"),
            "amount": float(amount)
        })

    return jsonify({
        "success": True,
        "total_income": float(total_income),
        "total_expense": float(total_expense),
        "net_savings": float(total_income - total_expense),

        "categories": [
            {
                "category": category,
                "amount": float(amount)
            }
            for category, amount in categories.items()
        ],

        "transactions": transaction_data
    })

# -----------------------------
# Group Expenses Page
# -----------------------------

@app.route("/groups", methods=["GET", "POST"])
@login_required
def groups_page():

    message = None
    message_type = None

    if request.method == "POST":

        group_name = request.form.get(
            "group_name", ""
        ).strip()

        if not group_name:
            message = "Please enter a group name."
            message_type = "error"

        elif len(group_name) > 100:
            message = "Group name cannot exceed 100 characters."
            message_type = "error"

        else:

            new_group = Group(
                group_name=group_name,
                created_by=current_user.id
            )

            try:
                db.session.add(new_group)
                db.session.flush()

                # Add creator as the first group member
                creator_membership = GroupMember(
                    group_id=new_group.id,
                    user_id=current_user.id,
                    role="admin"
                )

                db.session.add(creator_membership)
                db.session.commit()

                message = "Group created successfully!"
                message_type = "success"

            except Exception:
                db.session.rollback()
                app.logger.exception("Group creation failed.")

                message = "Unable to create group. Please try again."
                message_type = "error"

    # Fetch groups joined by the current user
    user_groups = Group.query.join(
        GroupMember,
        Group.id == GroupMember.group_id
    ).filter(
        GroupMember.user_id == current_user.id
    ).order_by(
        Group.id.desc()
    ).all()

    return render_template(
        "groups.html",
        groups=user_groups,
        message=message,
        message_type=message_type
    )


# -----------------------------
# Add Member to Group
# -----------------------------

@app.route("/groups/<int:group_id>/add-member", methods=["POST"])
@login_required
def add_group_member(group_id):

    email = request.form.get("email", "").strip().lower()

    # Check whether the current user is an admin of this group
    admin_membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id,
        role="admin"
    ).first()

    if not admin_membership:
        message = "Only group admins can add members."
        message_type = "error"

    elif not email:
        message = "Please enter the member's email address."
        message_type = "error"

    else:
        # Find the registered user by email
        new_user = User.query.filter(
            db.func.lower(User.email) == email
        ).first()

        if not new_user:
            message = "No registered user found with this email."
            message_type = "error"

        elif new_user.id == current_user.id:
            message = "You are already a member of this group."
            message_type = "error"

        else:
            # Check whether the user is already in the group
            existing_member = GroupMember.query.filter_by(
                group_id=group_id,
                user_id=new_user.id
            ).first()

            if existing_member:
                message = "This user is already a member."
                message_type = "error"

            else:
                try:
                    membership = GroupMember(
                        group_id=group_id,
                        user_id=new_user.id,
                        role="member"
                    )

                    db.session.add(membership)
                    db.session.commit()

                    message = "Member added successfully!"
                    message_type = "success"

                except Exception:
                    db.session.rollback()
                    app.logger.exception("Adding group member failed.")

                    message = "Unable to add member. Please try again."
                    message_type = "error"

    user_groups = Group.query.join(
        GroupMember,
        Group.id == GroupMember.group_id
    ).filter(
        GroupMember.user_id == current_user.id
    ).order_by(
        Group.id.desc()
    ).all()

    return render_template(
        "groups.html",
        groups=user_groups,
        message=message,
        message_type=message_type,
        selected_group_id=group_id
    )





# -----------------------------
# Individual Group Details Page
# -----------------------------

@app.route("/groups/<int:group_id>")
@login_required
def group_details(group_id):

    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    group = Group.query.get_or_404(group_id)

    members = GroupMember.query.filter_by(
        group_id=group_id
    ).all()

    shared_expenses = Transaction.query.filter_by(
        group_id=group_id,
        transaction_type="expense"
    ).order_by(
        Transaction.date.desc()
    ).all()

    return render_template(
        "group_details.html",
        group=group,
        members=members,
        current_membership=membership,
        shared_expenses=shared_expenses
    )



# -----------------------------
# Add Shared Group Expense
# -----------------------------

@app.route("/groups/<int:group_id>/add-expense", methods=["POST"])
@login_required
def add_group_expense(group_id):

    # Check whether the current user belongs to this group
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    amount_text = request.form.get("amount", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()

    # Validate amount
    try:
        amount = Decimal(amount_text)

        if not amount.is_finite() or amount <= 0:
            raise InvalidOperation

        if amount > Decimal("9999999999.99"):
            raise InvalidOperation

        amount = amount.quantize(Decimal("0.01"))

    except (InvalidOperation, ValueError):
        return "Please enter a valid positive expense amount.", 400

    if not category:
        return "Please enter an expense category.", 400

    if len(category) > 100:
        return "Category cannot exceed 100 characters.", 400

    if len(description) > 255:
        return "Description cannot exceed 255 characters.", 400

    # Get all group members
    group_members = GroupMember.query.filter_by(
        group_id=group_id
    ).order_by(GroupMember.id).all()

    if not group_members:
        return "This group has no members.", 400

    try:
        # Create shared transaction
        shared_expense = Transaction(
            amount=amount,
            category=category,
            transaction_type="expense",
            description=description,
            user_id=None,
            group_id=group_id,
            created_by=current_user.id
        )

        db.session.add(shared_expense)
        db.session.flush()

        # Convert amount into paise to split accurately
        total_paise = int(amount * 100)

        member_count = len(group_members)

        base_share = total_paise // member_count
        remaining_paise = total_paise % member_count

        # Create one share for every group member
        for index, member in enumerate(group_members):

            member_paise = base_share

            if index < remaining_paise:
                member_paise += 1

            share = TransactionSplit(
                transaction_id=shared_expense.id,
                user_id=member.user_id,
                share_amount=Decimal(member_paise) / 100
            )

            db.session.add(share)

        db.session.commit()

        return redirect(
            url_for("group_details", group_id=group_id)
        )

    except Exception:
        db.session.rollback()
        app.logger.exception("Shared expense creation failed.")
        return "Unable to add shared expense. Please try again.", 500


# -----------------------------
# Individual Group Expense Details
# -----------------------------

@app.route("/groups/<int:group_id>/expenses/<int:expense_id>")
@login_required
def group_expense_details(group_id, expense_id):

    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    group = Group.query.get_or_404(group_id)

    expense = Transaction.query.filter_by(
        id=expense_id,
        group_id=group_id,
        transaction_type="expense"
    ).first_or_404()

    splits = TransactionSplit.query.filter_by(
        transaction_id=expense.id
    ).all()

    split_details = []

    for split in splits:
        split_user = db.session.get(User, split.user_id)

        if split_user:
            split_details.append({
                "user": split_user,
                "share_amount": split.share_amount
            })

    creator = db.session.get(User, expense.created_by)

    return render_template(
        "group_expense_details.html",
        group=group,
        expense=expense,
        split_details=split_details,
        creator=creator,
        current_membership=membership
    )


# -----------------------------
# Delete Shared Group Expense
# -----------------------------

@app.route(
    "/groups/<int:group_id>/delete-expense/<int:expense_id>",
    methods=["POST"]
)
@login_required
def delete_group_expense(group_id, expense_id):

    # Check group membership
    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    # Find the shared expense
    expense = Transaction.query.filter_by(
        id=expense_id,
        group_id=group_id,
        transaction_type="expense"
    ).first_or_404()

    # Only the creator or group admin can delete
    if (
        expense.created_by != current_user.id
        and membership.role != "admin"
    ):
        return "You are not allowed to delete this expense.", 403

    try:
        # Delete member shares first
        TransactionSplit.query.filter_by(
            transaction_id=expense.id
        ).delete()

        # Delete the shared expense
        db.session.delete(expense)

        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Shared expense deletion failed.")
        return "Unable to delete shared expense.", 500

    return redirect(
        url_for("group_details", group_id=group_id)
    )

@app.route("/groups/<int:group_id>/balances")
@login_required
def group_balances(group_id):

    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    group = Group.query.get_or_404(group_id)

    members = GroupMember.query.filter_by(
        group_id=group_id
    ).all()

    member_balances = []

    # Store each member's balance using their user ID
    balance_map = {}

    for member in members:

        # Find expenses paid by this member
        paid_expenses = Transaction.query.filter_by(
            group_id=group_id,
            created_by=member.user_id,
            transaction_type="expense"
        ).order_by(
            Transaction.date.desc()
        ).all()

        # Calculate total paid
        paid_amount = sum(
            (
                Decimal(str(expense.amount))
                for expense in paid_expenses
            ),
            Decimal("0.00")
        )

        # Calculate total share
        share_amount = db.session.query(
            db.func.coalesce(
                db.func.sum(TransactionSplit.share_amount), 0
            )
        ).join(
            Transaction,
            Transaction.id == TransactionSplit.transaction_id
        ).filter(
            Transaction.group_id == group_id,
            TransactionSplit.user_id == member.user_id,
            Transaction.transaction_type == "expense"
        ).scalar()

        share_amount = Decimal(str(share_amount or 0))

        # Original balance: paid minus personal share
        balance = paid_amount - share_amount

        balance_map[member.user_id] = balance

        # Calculate spending by category
        category_totals = {}

        for expense in paid_expenses:

            category = expense.category or "Other"

            category_totals[category] = (
                category_totals.get(
                    category,
                    Decimal("0.00")
                )
                + Decimal(str(expense.amount))
            )

        member_balances.append({
            "member": member,
            "paid": paid_amount,
            "share": share_amount,
            "balance": balance,
            "paid_expenses": paid_expenses,
            "category_totals": category_totals
        })

    # --------------------------------
    # Apply recorded settlements
    # --------------------------------

    settlements = Settlement.query.filter_by(
        group_id=group_id
    ).all()

    for settlement in settlements:

        amount = Decimal(str(settlement.amount))

        # The payer's outstanding debt decreases
        if settlement.paid_by in balance_map:
            balance_map[settlement.paid_by] += amount

        # The receiver's amount to receive decreases
        if settlement.received_by in balance_map:
            balance_map[settlement.received_by] -= amount

    # Update each member's final balance
    for item in member_balances:

        user_id = item["member"].user_id

        item["balance"] = balance_map[user_id]

    # --------------------------------
    # Calculate suggested payments
    # --------------------------------

    debtors = []
    creditors = []

    for item in member_balances:

        balance = item["balance"]

        if balance < 0:
            debtors.append({
                "member": item["member"],
                "remaining": abs(balance)
            })

        elif balance > 0:
            creditors.append({
                "member": item["member"],
                "remaining": balance
            })

    settlement_suggestions = []

    debtor_index = 0
    creditor_index = 0

    while (
        debtor_index < len(debtors)
        and creditor_index < len(creditors)
    ):

        debtor = debtors[debtor_index]
        creditor = creditors[creditor_index]

        payment_amount = min(
            debtor["remaining"],
            creditor["remaining"]
        )

        settlement_suggestions.append({
            "from_member": debtor["member"],
            "to_member": creditor["member"],
            "amount": payment_amount
        })

        debtor["remaining"] -= payment_amount
        creditor["remaining"] -= payment_amount

        if debtor["remaining"] == 0:
            debtor_index += 1

        if creditor["remaining"] == 0:
            creditor_index += 1

    return render_template(
        "group_balances.html",
        group=group,
        member_balances=member_balances,
        settlement_suggestions=settlement_suggestions,
        current_membership=membership
    )
def validate_settlement_proof(file):

    if not file or not file.filename:
        return None, None, "No file uploaded."

    filename = secure_filename(file.filename)

    if not filename or "." not in filename:
        return None, None, "Invalid filename."

    extension = filename.rsplit(".", 1)[1].lower()

    allowed_extensions = {
        "png", "jpg", "jpeg", "pdf"
    }

    if extension not in allowed_extensions:
        return None, None, "Only PNG, JPG, JPEG and PDF files are allowed."

    # Read file and check maximum size: 5 MB
    file_data = file.read(5 * 1024 * 1024 + 1)
    file.seek(0)

    if not file_data:
        return None, None, "The uploaded file is empty."

    if len(file_data) > 5 * 1024 * 1024:
        return None, None, "File size cannot exceed 5 MB."

    # Validate actual image content
    if extension in {"png", "jpg", "jpeg"}:

        try:
            image = Image.open(BytesIO(file_data))

            expected_format = {
                "png": "PNG",
                "jpg": "JPEG",
                "jpeg": "JPEG"
            }[extension]

            if image.format != expected_format:
                return None, None, "File extension does not match image format."

            image.verify()

        except Exception:
            return None, None, "Invalid or corrupted image. Upload a genuine image."

    # Validate actual PDF content
    elif extension == "pdf":

        try:
            pdf = PdfReader(BytesIO(file_data), strict=True)

            if pdf.is_encrypted:
                return None, None, "Password-protected PDFs are not allowed."

            if len(pdf.pages) == 0:
                return None, None, "The PDF does not contain any pages."

        except Exception:
            return None, None, "Invalid or corrupted PDF file."

    return file_data, filename, None


@app.route("/groups/<int:group_id>/settle-up", methods=["POST"])
@login_required
def record_group_settlement(group_id):

    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    receiver_id = request.form.get("received_by", type=int)
    amount_raw = request.form.get("amount", "").strip()
    note = request.form.get("note", "").strip()
    proof_file = request.files.get("proof_file")

    if not receiver_id or not amount_raw:
        flash("Please enter the payment details.", "error")
        return redirect(url_for("group_balances", group_id=group_id))

    if receiver_id == current_user.id:
        flash("You cannot pay yourself.", "error")
        return redirect(url_for("group_balances", group_id=group_id))

    receiver_membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=receiver_id
    ).first()

    if not receiver_membership:
        return "Invalid group member.", 403

    # Validate amount
    try:
        amount = Decimal(amount_raw)

        if (
            not amount.is_finite()
            or amount <= 0
            or amount > Decimal("9999999999.99")
        ):
            raise InvalidOperation

        amount = amount.quantize(Decimal("0.01"))

    except (InvalidOperation, ValueError, TypeError):
        flash("Enter a valid payment amount.", "error")
        return redirect(url_for("group_balances", group_id=group_id))

    if len(note) > 255:
        flash("Payment note cannot exceed 255 characters.", "error")
        return redirect(url_for("group_balances", group_id=group_id))

    # Validate optional proof
    original_filename = None
    stored_filename = None

    if proof_file and proof_file.filename:

        file_data, original_filename, error = validate_settlement_proof(
            proof_file
        )

        if error:
            flash(error, "error")
            return redirect(url_for("group_balances", group_id=group_id))

        extension = original_filename.rsplit(".", 1)[1].lower()
        stored_filename = uuid.uuid4().hex + "." + extension

    # Calculate current group balances
    members = GroupMember.query.filter_by(
        group_id=group_id
    ).all()

    balance_map = {}

    for member in members:

        expenses = Transaction.query.filter_by(
            group_id=group_id,
            created_by=member.user_id,
            transaction_type="expense"
        ).all()

        paid = sum(
            (Decimal(str(expense.amount)) for expense in expenses),
            Decimal("0.00")
        )

        share = db.session.query(
            db.func.coalesce(
                db.func.sum(TransactionSplit.share_amount), 0
            )
        ).join(
            Transaction,
            Transaction.id == TransactionSplit.transaction_id
        ).filter(
            Transaction.group_id == group_id,
            TransactionSplit.user_id == member.user_id,
            Transaction.transaction_type == "expense"
        ).scalar()

        balance_map[member.user_id] = (
            paid - Decimal(str(share or 0))
        )

    # Apply previous settlements
    previous_settlements = Settlement.query.filter_by(
        group_id=group_id
    ).all()

    for settlement in previous_settlements:

        payment = Decimal(str(settlement.amount))

        balance_map[settlement.paid_by] += payment
        balance_map[settlement.received_by] -= payment

    payer_balance = balance_map[current_user.id]
    receiver_balance = balance_map[receiver_id]

    if payer_balance >= 0 or receiver_balance <= 0:
        flash(
            "There is no outstanding payment between these members.",
            "error"
        )
        return redirect(url_for("group_balances", group_id=group_id))

    maximum_payment = min(
        abs(payer_balance),
        receiver_balance
    )

    if amount > maximum_payment:
        flash(
            f"Payment cannot exceed ₹{maximum_payment:.2f}.",
            "error"
        )
        return redirect(url_for("group_balances", group_id=group_id))

    # Create settlement
    settlement = Settlement(
        group_id=group_id,
        paid_by=current_user.id,
        received_by=receiver_id,
        amount=amount,
        note=note or None
    )

    saved_path = None

    try:
        db.session.add(settlement)
        db.session.flush()

        # Save proof only if the user uploaded one
        if stored_filename:

            upload_folder = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "uploads",
                "settlement_proofs"
            )

            os.makedirs(upload_folder, exist_ok=True)

            saved_path = os.path.join(
                upload_folder,
                stored_filename
            )

            proof_file.save(saved_path)

            proof = SettlementProof(
                settlement_id=settlement.id,
                uploaded_by=current_user.id,
                stored_filename=stored_filename,
                original_filename=original_filename
            )

            db.session.add(proof)

        db.session.commit()

    except Exception:
        db.session.rollback()

        if saved_path and os.path.exists(saved_path):
            os.remove(saved_path)

        app.logger.exception("Settlement recording failed.")
        flash("Unable to record payment. Please try again.", "error")
        return redirect(url_for("group_balances", group_id=group_id))

    flash("Payment recorded successfully!", "success")

    return redirect(url_for("group_balances", group_id=group_id))


@app.route("/groups/<int:group_id>/settlements")
@login_required
def group_settlement_history(group_id):

    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    group = Group.query.get_or_404(group_id)

    settlements = Settlement.query.filter_by(
        group_id=group_id
    ).order_by(
        Settlement.payment_date.desc()
    ).all()

    history = []

    for settlement in settlements:

        payer = db.session.get(User, settlement.paid_by)
        receiver = db.session.get(User, settlement.received_by)

        proof = SettlementProof.query.filter_by(
            settlement_id=settlement.id
        ).first()

        history.append({
            "settlement": settlement,
            "payer": payer,
            "receiver": receiver,
            "proof": proof
        })

    return render_template(
        "group_settlement_history.html",
        group=group,
        history=history,
        current_membership=membership
    )

@app.route(
    "/groups/<int:group_id>/settlements/<int:settlement_id>/proof"
)
@login_required
def download_settlement_proof(group_id, settlement_id):

    membership = GroupMember.query.filter_by(
        group_id=group_id,
        user_id=current_user.id
    ).first()

    if not membership:
        return "You are not a member of this group.", 403

    settlement = Settlement.query.filter_by(
        id=settlement_id,
        group_id=group_id
    ).first_or_404()

    proof = SettlementProof.query.filter_by(
        settlement_id=settlement.id
    ).first_or_404()

    upload_folder = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "uploads",
        "settlement_proofs"
    )

    return send_from_directory(
        upload_folder,
        proof.stored_filename,
        as_attachment=True,
        download_name=proof.original_filename
    )

# =========================================
# SAVINGS GOALS API
# =========================================

def savings_goal_to_dict(goal):

    remaining = max(
        Decimal("0.00"),
        goal.target_amount - goal.saved_amount
    )

    percentage = min(
        100,
        float(goal.saved_amount / goal.target_amount * 100)
    )

    return {
        "id": goal.id,
        "goal_name": goal.goal_name,
        "target_amount": float(goal.target_amount),
        "saved_amount": float(goal.saved_amount),
        "remaining_amount": float(remaining),
        "percentage": round(percentage, 2),
        "deadline": (
            goal.deadline.isoformat()
            if goal.deadline else ""
        ),
        "completed": goal.saved_amount >= goal.target_amount
    }


# GET: Fetch goals
# POST: Create a goal

@app.route("/api/savings-goals", methods=["GET", "POST"])
@login_required
def savings_goals_api():

    if request.method == "GET":

        goals = SavingsGoal.query.filter_by(
            user_id=current_user.id
        ).order_by(
            SavingsGoal.created_at.desc()
        ).all()

        return jsonify({
            "success": True,
            "goals": [
                savings_goal_to_dict(goal)
                for goal in goals
            ]
        })

    data = request.get_json(silent=True) or {}

    goal_name = str(
        data.get("goal_name", "")
    ).strip()

    if not goal_name or len(goal_name) > 150:
        return jsonify({
            "success": False,
            "message": "Enter a goal name (maximum 150 characters)."
        }), 400

    try:
        target_amount = Decimal(
            str(data.get("target_amount", ""))
        )

        if (
            not target_amount.is_finite()
            or target_amount <= 0
            or target_amount > Decimal("9999999999.99")
        ):
            raise InvalidOperation

        target_amount = target_amount.quantize(
            Decimal("0.01")
        )

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Enter a valid target amount."
        }), 400

    deadline_value = str(
        data.get("deadline", "")
    ).strip()

    try:
        deadline = (
            datetime.strptime(
                deadline_value, "%Y-%m-%d"
            ).date()
            if deadline_value else None
        )

    except ValueError:
        return jsonify({
            "success": False,
            "message": "Enter a valid deadline."
        }), 400

    new_goal = SavingsGoal(
        user_id=current_user.id,
        goal_name=goal_name,
        target_amount=target_amount,
        saved_amount=Decimal("0.00"),
        deadline=deadline
    )

    try:
        db.session.add(new_goal)
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Savings goal creation failed.")

        return jsonify({
            "success": False,
            "message": "Unable to create the savings goal."
        }), 500

    return jsonify({
        "success": True,
        "message": "Savings goal created successfully!",
        "goal": savings_goal_to_dict(new_goal)
    }), 201


# ADD MONEY TO A GOAL

@app.route(
    "/api/savings-goals/<int:goal_id>/add",
    methods=["POST"]
)
@login_required
def add_savings_to_goal(goal_id):

    goal = SavingsGoal.query.filter_by(
        id=goal_id,
        user_id=current_user.id
    ).first()

    if not goal:
        return jsonify({
            "success": False,
            "message": "Savings goal not found."
        }), 404

    data = request.get_json(silent=True) or {}

    try:
        amount = Decimal(
            str(data.get("amount", ""))
        )

        if (
            not amount.is_finite()
            or amount <= 0
            or amount > Decimal("9999999999.99")
        ):
            raise InvalidOperation

        amount = amount.quantize(Decimal("0.01"))

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Enter a valid positive amount."
        }), 400

    goal.saved_amount += amount

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Adding savings failed.")

        return jsonify({
            "success": False,
            "message": "Unable to add savings."
        }), 500

    return jsonify({
        "success": True,
        "message": "Money added successfully!",
        "goal": savings_goal_to_dict(goal)
    })


# EDIT A GOAL

@app.route(
    "/api/savings-goals/<int:goal_id>",
    methods=["PUT"]
)
@login_required
def edit_savings_goal(goal_id):

    goal = SavingsGoal.query.filter_by(
        id=goal_id,
        user_id=current_user.id
    ).first()

    if not goal:
        return jsonify({
            "success": False,
            "message": "Savings goal not found."
        }), 404

    data = request.get_json(silent=True) or {}

    goal_name = str(
        data.get("goal_name", "")
    ).strip()

    if not goal_name or len(goal_name) > 150:
        return jsonify({
            "success": False,
            "message": "Enter a valid goal name."
        }), 400

    try:
        target_amount = Decimal(
            str(data.get("target_amount", ""))
        )

        if (
            not target_amount.is_finite()
            or target_amount <= 0
            or target_amount > Decimal("9999999999.99")
            or target_amount < goal.saved_amount
        ):
            raise InvalidOperation

        target_amount = target_amount.quantize(
            Decimal("0.01")
        )

    except (InvalidOperation, ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Target must be valid and cannot be less than the amount already saved."
        }), 400

    deadline_value = str(
        data.get("deadline", "")
    ).strip()

    try:
        deadline = (
            datetime.strptime(
                deadline_value, "%Y-%m-%d"
            ).date()
            if deadline_value else None
        )

    except ValueError:
        return jsonify({
            "success": False,
            "message": "Enter a valid deadline."
        }), 400

    goal.goal_name = goal_name
    goal.target_amount = target_amount
    goal.deadline = deadline

    try:
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Savings goal update failed.")

        return jsonify({
            "success": False,
            "message": "Unable to update savings goal."
        }), 500

    return jsonify({
        "success": True,
        "message": "Savings goal updated successfully!",
        "goal": savings_goal_to_dict(goal)
    })


# DELETE A GOAL

@app.route(
    "/api/savings-goals/<int:goal_id>",
    methods=["DELETE"]
)
@login_required
def delete_savings_goal(goal_id):

    goal = SavingsGoal.query.filter_by(
        id=goal_id,
        user_id=current_user.id
    ).first()

    if not goal:
        return jsonify({
            "success": False,
            "message": "Savings goal not found."
        }), 404

    try:
        db.session.delete(goal)
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("Savings goal deletion failed.")

        return jsonify({
            "success": False,
            "message": "Unable to delete savings goal."
        }), 500

    return jsonify({
        "success": True,
        "message": "Savings goal deleted successfully!"
    })



# -----------------------------
# Create Database Tables
# -----------------------------

with app.app_context():

    db.create_all()


# -----------------------------
# Run Flask Application
# -----------------------------

if __name__ == "__main__":

    app.run(debug=False, use_reloader=False)
