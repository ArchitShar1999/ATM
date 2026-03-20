from flask import Flask, request, jsonify, session
from flask_cors import CORS
from datetime import datetime
import uuid

from database import db, Account, Transaction
from auth import hash_pin, verify_pin

app = Flask(__name__)
app.secret_key = "atm-super-secret-key-change-in-prod"
CORS(app, supports_credentials=True)

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///atm.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)


# ──────────────────────────────────────────
#  HELPERS
# ──────────────────────────────────────────

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "account_id" not in session:
            return jsonify({"success": False, "message": "Unauthorized. Please login first."}), 401
        return f(*args, **kwargs)
    return decorated


def get_current_account():
    return Account.query.get(session["account_id"])


# ──────────────────────────────────────────
#  AUTH ROUTES
# ──────────────────────────────────────────

@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json()
    account_number = data.get("account_number", "").strip()
    pin = data.get("pin", "").strip()

    if not account_number or not pin:
        return jsonify({"success": False, "message": "Account number and PIN are required."}), 400

    account = Account.query.filter_by(account_number=account_number).first()

    if not account:
        return jsonify({"success": False, "message": "Account not found."}), 404

    if account.is_locked:
        return jsonify({"success": False, "message": "Account is locked. Contact support."}), 403

    if not verify_pin(pin, account.pin_hash):
        account.failed_attempts += 1
        if account.failed_attempts >= 3:
            account.is_locked = True
            db.session.commit()
            return jsonify({"success": False, "message": "Too many failed attempts. Account locked."}), 403
        db.session.commit()
        remaining = 3 - account.failed_attempts
        return jsonify({"success": False, "message": f"Incorrect PIN. {remaining} attempt(s) remaining."}), 401

    # Successful login
    account.failed_attempts = 0
    account.last_login = datetime.utcnow()
    db.session.commit()

    session["account_id"] = account.id
    session["session_token"] = str(uuid.uuid4())

    return jsonify({
        "success": True,
        "message": "Login successful.",
        "data": {
            "name": account.name,
            "account_number": account.account_number,
            "account_type": account.account_type,
            "last_login": account.last_login.strftime("%d %b %Y, %H:%M") if account.last_login else None
        }
    })


@app.route("/api/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."})


# ──────────────────────────────────────────
#  ACCOUNT ROUTES
# ──────────────────────────────────────────

@app.route("/api/balance", methods=["GET"])
@login_required
def get_balance():
    account = get_current_account()
    return jsonify({
        "success": True,
        "data": {
            "balance": float(account.balance),
            "account_number": account.account_number,
            "account_type": account.account_type,
            "name": account.name
        }
    })


@app.route("/api/transactions", methods=["GET"])
@login_required
def get_transactions():
    account = get_current_account()
    limit = request.args.get("limit", 10, type=int)
    txns = Transaction.query.filter_by(account_id=account.id)\
        .order_by(Transaction.created_at.desc()).limit(limit).all()

    return jsonify({
        "success": True,
        "data": [t.to_dict() for t in txns]
    })


@app.route("/api/withdraw", methods=["POST"])
@login_required
def withdraw():
    data = request.get_json()
    amount = data.get("amount", 0)

    try:
        amount = float(amount)
    except (ValueError, TypeError):
        return jsonify({"success": False, "message": "Invalid amount."}), 400

    if amount <= 0:
        return jsonify({"success": False, "message": "Amount must be greater than zero."}), 400
    if amount % 100 != 0:
        return jsonify({"success": False, "message": "Amount must be in multiples of ₹100."}), 400
    if amount > 20000:
        return jsonify({"success": False, "message": "Withdrawal limit is ₹20,000 per transaction."}), 400

    account = get_current_account()

    if account.balance < amount:
        return jsonify({"success": False, "message": "Insufficient balance."}), 400

    account.balance -= amount
    txn = Transaction(
        account_id=account.id,
        type="DEBIT",
        amount=amount,
        description=f"ATM Withdrawal",
        balance_after=account.balance
    )
    db.session.add(txn)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": f"₹{amount:,.0f} withdrawn successfully.",
        "data": {"new_balance": float(account.balance)}
    })


@app.route("/api/deposit", methods=["POST"])
@login_required
def deposit():
    data = request.get_json()
    amount = data.get("amount", 0)

    try:
        amount = float(amount)
    except (ValueError, TypeError):
        return jsonify({"success": False, "message": "Invalid amount."}), 400

    if amount <= 0:
        return jsonify({"success": False, "message": "Amount must be greater than zero."}), 400

    account = get_current_account()
    account.balance += amount

    txn = Transaction(
        account_id=account.id,
        type="CREDIT",
        amount=amount,
        description="Cash Deposit",
        balance_after=account.balance
    )
    db.session.add(txn)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": f"₹{amount:,.0f} deposited successfully.",
        "data": {"new_balance": float(account.balance)}
    })


@app.route("/api/change-pin", methods=["POST"])
@login_required
def change_pin():
    data = request.get_json()
    old_pin = data.get("old_pin", "").strip()
    new_pin = data.get("new_pin", "").strip()

    if not old_pin or not new_pin:
        return jsonify({"success": False, "message": "Both old and new PIN are required."}), 400
    if len(new_pin) != 4 or not new_pin.isdigit():
        return jsonify({"success": False, "message": "New PIN must be exactly 4 digits."}), 400

    account = get_current_account()

    if not verify_pin(old_pin, account.pin_hash):
        return jsonify({"success": False, "message": "Old PIN is incorrect."}), 401

    account.pin_hash = hash_pin(new_pin)
    db.session.commit()

    return jsonify({"success": True, "message": "PIN changed successfully."})


# ──────────────────────────────────────────
#  SEED + RUN
# ──────────────────────────────────────────

def seed_data():
    """Create sample accounts if DB is empty."""
    if Account.query.count() == 0:
        sample_accounts = [
            Account(
                account_number="12345678",
                name="Rajesh Kumar",
                pin_hash=hash_pin("4987"),
                balance=48250.00,
                account_type="Savings"
            ),
            Account(
                account_number="87654321",
                name="Priya Sharma",
                pin_hash=hash_pin("4321"),
                balance=123500.00,
                account_type="Current"
            ),
            Account(
                account_number="11223344",
                name="Amit Patel",
                pin_hash=hash_pin("2580"),
                balance=9875.50,
                account_type="Savings"
            ),

            Account(
                account_number="558754864",
                name="Subash Patel",
                pin_hash=hash_pin("7894"),
                balance=500023.00,
                account_type="Savings"
            ),
        ]
        db.session.bulk_save_objects(sample_accounts)
        db.session.commit()
        print("✅ Sample accounts seeded.")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_data()
    print("🏧 ATM Backend running at http://localhost:5000")
    app.run(debug=True, port=5000)
