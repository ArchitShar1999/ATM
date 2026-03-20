# 🏧 ATM Mini Project — Python Flask Backend

## Project Structure
```
atm_backend/
├── app.py          ← Flask app & API routes
├── database.py     ← SQLAlchemy models (Account, Transaction)
├── auth.py         ← PIN hashing / verification (SHA-256 + salt)
├── frontend.html   ← Connected HTML frontend
├── requirements.txt
└── README.md
```

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Start the server
```bash
python app.py
```
Server runs at **http://localhost:5000**
Database `atm.db` is created automatically with 3 sample accounts.

### 3. Open the frontend
Open `frontend.html` in your browser.

---

## API Endpoints

| Method | Endpoint           | Description               | Auth |
|--------|--------------------|---------------------------|------|
| POST   | `/api/login`       | Login with account + PIN  | ❌   |
| POST   | `/api/logout`      | Logout                    | ✅   |
| GET    | `/api/balance`     | Get current balance       | ✅   |
| GET    | `/api/transactions`| Last N transactions       | ✅   |
| POST   | `/api/withdraw`    | Withdraw cash             | ✅   |
| POST   | `/api/deposit`     | Deposit cash              | ✅   |
| POST   | `/api/change-pin`  | Change PIN                | ✅   |

---

## Sample Accounts

| Account No. | PIN  | Name          | Balance      |
|-------------|------|---------------|--------------|
| 12345678    | 1234 | Rajesh Kumar  | ₹48,250.00   |
| 87654321    | 4321 | Priya Sharma  | ₹1,23,500.00 |
| 11223344    | 2580 | Amit Patel    | ₹9,875.50    |

---

## Security Features
- PINs stored as **SHA-256 hashed** with random salt (never plain text)
- Account **locks after 3 failed PIN attempts**
- Session-based authentication with Flask sessions
- Withdrawal limit: ₹20,000 per transaction
- Amounts must be multiples of ₹100

---

## Tech Stack
- **Backend**: Python, Flask, Flask-SQLAlchemy, Flask-CORS
- **Database**: SQLite (auto-created)
- **Frontend**: Vanilla HTML/CSS/JS (retro terminal aesthetic)
