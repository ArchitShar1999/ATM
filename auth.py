import hashlib
import os


def hash_pin(pin: str) -> str:
    """Hash a PIN using SHA-256 with a random salt."""
    salt = os.urandom(16).hex()
    hashed = hashlib.sha256((salt + pin).encode()).hexdigest()
    return f"{salt}:{hashed}"


def verify_pin(pin: str, stored_hash: str) -> bool:
    """Verify a plain PIN against a stored hash."""
    try:
        salt, hashed = stored_hash.split(":")
        return hashlib.sha256((salt + pin).encode()).hexdigest() == hashed
    except Exception:
        return False
