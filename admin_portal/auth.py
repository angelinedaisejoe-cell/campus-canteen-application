"""Admin accounts: sign up, log in, password hashing.

Passwords are never stored. Only a salted PBKDF2-SHA256 hash is saved in
data/admins.csv.
"""

import hashlib
import hmac
import math
import os
import re
import time
from datetime import datetime

import streamlit as st

import data_store as ds

ITERATIONS = 200_000
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 300
USERNAME_RE = re.compile(r"[a-z0-9_.-]{3,30}")
SESSION_KEY = "admin_user"

# Used only if no code is configured. Set your own in .streamlit/secrets.toml.
_DEFAULT_CODE = "CHRIST-ADMIN-2026"

_failed = {}  # username -> (failed attempts, time of last failure)


# ==================================================
# Passwords
# ==================================================

def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        salt_hex, hash_hex = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt_hex), ITERATIONS
        )
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, AttributeError):
        return False


_DUMMY_HASH = hash_password("not-a-real-password")


# ==================================================
# Sign-up code
# ==================================================

def signup_code():
    try:
        return str(st.secrets["admin_signup_code"])
    except Exception:
        return os.environ.get("CANTEEN_ADMIN_SIGNUP_CODE", _DEFAULT_CODE)


def using_default_code():
    return signup_code() == _DEFAULT_CODE


# ==================================================
# Sign up
# ==================================================

def create_admin(full_name, username, password, confirm, code):
    """Returns a list of error messages. An empty list means the account was created."""
    if not hmac.compare_digest(code.strip().encode(), signup_code().encode()):
        return ["Invalid admin access code."]

    errors = []
    full_name = full_name.strip()
    username = username.strip().lower()

    if not full_name:
        errors.append("Please enter your full name.")
    if not USERNAME_RE.fullmatch(username):
        errors.append(
            "Username must be 3-30 characters: lowercase letters, numbers, . _ or -"
        )
    if len(password) < 8 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        errors.append("Password must be at least 8 characters and include a letter and a number.")
    if password != confirm:
        errors.append("Passwords do not match.")

    admins = ds.load_admins()
    if username in admins["username"].tolist():
        errors.append("That username is already taken.")

    if errors:
        return errors

    ds.add_admin(
        {
            "username": username,
            "full_name": full_name,
            "password_hash": hash_password(password),
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )
    return []


# ==================================================
# Log in
# ==================================================

def _lock_remaining(username):
    count, last = _failed.get(username, (0, 0.0))
    if count < MAX_FAILED_ATTEMPTS:
        return 0
    remaining = LOCKOUT_SECONDS - (time.time() - last)
    if remaining <= 0:
        _failed.pop(username, None)
        return 0
    return remaining


def _register_failure(username):
    count, last = _failed.get(username, (0, 0.0))
    if time.time() - last > LOCKOUT_SECONDS:
        count = 0
    _failed[username] = (count + 1, time.time())


def authenticate(username, password):
    """Returns (user_dict, None) on success or (None, error_message)."""
    username = username.strip().lower()

    wait = _lock_remaining(username)
    if wait:
        minutes = math.ceil(wait / 60)
        return None, f"Too many failed attempts. Try again in {minutes} minute(s)."

    admins = ds.load_admins()
    match = admins[admins["username"] == username]

    # Always run one hash check so response time does not reveal valid usernames.
    stored = match.iloc[0]["password_hash"] if not match.empty else _DUMMY_HASH
    valid = verify_password(password, stored)

    if match.empty or not valid:
        _register_failure(username)
        return None, "Incorrect username or password."

    _failed.pop(username, None)
    row = match.iloc[0]
    return {"username": row["username"], "full_name": row["full_name"]}, None


# ==================================================
# Session
# ==================================================

def current_admin():
    return st.session_state.get(SESSION_KEY)


def login(user):
    st.session_state[SESSION_KEY] = user


def logout():
    st.session_state.pop(SESSION_KEY, None)
