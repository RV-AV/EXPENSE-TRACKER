
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()


# --------------------------------
# 1. Users Table
# --------------------------------

class User(UserMixin, db.Model):

    id = db.Column(db.Integer, primary_key=True)

    full_name = db.Column(db.String(150), nullable=False)

    username = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    email = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    phone = db.Column(db.String(20))

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )


# --------------------------------
# 2. Groups Table
# --------------------------------

class Group(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    group_name = db.Column(
        db.String(100),
        nullable=False
    )

    members = db.relationship(
       "GroupMember",
        backref="group",
        cascade="all, delete-orphan"
    )

    created_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )


# --------------------------------
# 3. Group Members Table
# --------------------------------

class GroupMember(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    group_id = db.Column(
        db.Integer,
        db.ForeignKey("group.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    role = db.Column(
        db.String(20),
        default="member"
    )
    user = db.relationship(
       "User",
        backref="group_memberships"
    )

    __table_args__ = (
        db.UniqueConstraint("group_id", "user_id"),
    )


# --------------------------------
# 4. Transactions Table
# --------------------------------

class Transaction(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    category = db.Column(
        db.String(100),
        nullable=False
    )

    transaction_type = db.Column(
        db.String(20),
        nullable=False
    )

    description = db.Column(
        db.String(255)
    )

    date = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    # Personal transaction owner
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=True
    )

    # Shared group transaction
    group_id = db.Column(
        db.Integer,
        db.ForeignKey("group.id"),
        nullable=True
    )

    # Person who created the transaction
    created_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )


# --------------------------------
# 5. Transaction Splits Table
# --------------------------------

class TransactionSplit(db.Model):

    id = db.Column(db.Integer, primary_key=True)

    transaction_id = db.Column(
        db.Integer,
        db.ForeignKey("transaction.id"),
        nullable=False
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    share_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

class PasswordResetOTP(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    otp_hash = db.Column(db.String(255), nullable=False)

    expires_at = db.Column(db.DateTime, nullable=False)

    attempts = db.Column(db.Integer, default=0)

    verified = db.Column(db.Boolean, default=False)

    used = db.Column(db.Boolean, default=False)

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )



# --------------------------------
# 7. Budgets Table
# --------------------------------

class Budget(db.Model):

    __tablename__ = "budgets"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    category = db.Column(
        db.String(100),
        nullable=False
    )

    amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    month = db.Column(
        db.Integer,
        nullable=False
    )

    year = db.Column(
        db.Integer,
        nullable=False
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

    __table_args__ = (
        db.UniqueConstraint(
            "user_id",
            "category",
            "month",
            "year",
            name="unique_user_category_month_budget"
        ),
    )


# --------------------------------
# 8. Savings Goals Table
# --------------------------------

class SavingsGoal(db.Model):

    __tablename__ = "savings_goals"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    goal_name = db.Column(
        db.String(150),
        nullable=False
    )

    target_amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    saved_amount = db.Column(
        db.Numeric(12, 2),
        default=0.00,
        nullable=False
    )

    deadline = db.Column(
        db.Date,
        nullable=True
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )

# --------------------------------
# 9. Group Settlements Table
# --------------------------------

class Settlement(db.Model):

    __tablename__ = "settlements"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    group_id = db.Column(
        db.Integer,
        db.ForeignKey("group.id"),
        nullable=False
    )

    # Person who sends the payment
    paid_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    # Person who receives the payment
    received_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    amount = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    note = db.Column(
        db.String(255),
        nullable=True
    )

    payment_date = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )

class SettlementProof(db.Model):

    __tablename__ = "settlement_proofs"

    id = db.Column(db.Integer, primary_key=True)

    settlement_id = db.Column(
        db.Integer,
        db.ForeignKey("settlements.id"),
        unique=True,
        nullable=False
    )

    uploaded_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    stored_filename = db.Column(
        db.String(255),
        nullable=False
    )

    original_filename = db.Column(
        db.String(255),
        nullable=False
    )

    uploaded_at = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        nullable=False
    )
