from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Account(db.Model):
    __tablename__ = "accounts"

    id             = db.Column(db.Integer, primary_key=True)
    account_number = db.Column(db.String(20), unique=True, nullable=False)
    name           = db.Column(db.String(100), nullable=False)
    pin_hash       = db.Column(db.String(256), nullable=False)
    balance        = db.Column(db.Float, default=0.0)
    account_type   = db.Column(db.String(20), default="Savings")
    failed_attempts= db.Column(db.Integer, default=0)
    is_locked      = db.Column(db.Boolean, default=False)
    last_login     = db.Column(db.DateTime, nullable=True)
    created_at     = db.Column(db.DateTime, default=datetime.utcnow)

    transactions   = db.relationship("Transaction", backref="account", lazy=True)

    def __repr__(self):
        return f"<Account {self.account_number} - {self.name}>"


class Transaction(db.Model):
    __tablename__ = "transactions"

    id           = db.Column(db.Integer, primary_key=True)
    account_id   = db.Column(db.Integer, db.ForeignKey("accounts.id"), nullable=False)
    type         = db.Column(db.String(10), nullable=False)   # CREDIT / DEBIT
    amount       = db.Column(db.Float, nullable=False)
    description  = db.Column(db.String(200), default="")
    balance_after= db.Column(db.Float, nullable=False)
    created_at   = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":           self.id,
            "type":         self.type,
            "amount":       float(self.amount),
            "description":  self.description,
            "balance_after":float(self.balance_after),
            "date":         self.created_at.strftime("%d %b %Y"),
            "time":         self.created_at.strftime("%H:%M"),
        }
