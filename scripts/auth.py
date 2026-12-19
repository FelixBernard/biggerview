"""Passwords, sessions and the limit on failed logins."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from flask import after_this_request, request
import sql.sql as sql
from config import Config
from user.user import User

COOKIE = "bv_session"
SESSION_DAYS = 90           # counted from the last use
PENDING_MINUTES = 15        # password checked, the code from the authenticator app is missing
FAILED_WINDOW = timedelta(minutes=15)
MAX_FAILED_EMAIL = 10
MAX_FAILED_IP = 30
MIN_PASSWORD = 8

hasher = PasswordHasher()   # argon2id with the defaults of RFC 9106
DUMMY_HASH = hasher.hash("dummy")   # unknown emails are checked against it, so they take as long as wrong passwords
LEGACY = "sha512"           # older versions stored sha512(password + salt), sql/migrate.py wrapped those in argon2


def now() -> datetime:
    """UTC without tzinfo, as the DATETIME columns store it."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def hash_password(password:str) -> str:
    return hasher.hash(password)

def legacy_hash(password:str) -> str:
    return hashlib.sha512((password + Config.SALT).encode()).hexdigest()

def check_password(stored:str, password:str) -> bool:
    try:
        if stored.startswith(LEGACY + "$"):
            return Config.SALT is not None and hasher.verify(stored[len(LEGACY):], legacy_hash(password))
        return hasher.verify(stored, password)
    except (VerificationError, InvalidHashError):
        return False

def needs_rehash(stored:str) -> bool:
    return stored.startswith(LEGACY + "$") or hasher.check_needs_rehash(stored)

def create_account(email:str, password:str, role:str="member"):
    """Returns False or the error as text."""
    return sql.insert_query("INSERT INTO account (email, password, role, created) VALUES (%s, %s, %s, %s)", (email.strip().lower(), hash_password(password), role, now()))


def client_ip() -> str:
    return (request.headers.get("Cf-Connecting-Ip") or request.access_route[0])[:45]

def user_agent() -> str:
    return (request.headers.get("User-Agent") or "")[:255]

def token_hash(token:str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(account_id:int, pending:bool=False):
    """Returns the token for the cookie, None on an error. The DB only stores its hash."""
    token = secrets.token_urlsafe(32)
    lifetime = timedelta(minutes=PENDING_MINUTES) if pending else timedelta(days=SESSION_DAYS)
    err = sql.insert_query("INSERT INTO account_session (token_hash, account_id, pending, created, last_seen, expires, ip, user_agent) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
        (token_hash(token), account_id, pending, now(), now(), now() + lifetime, client_ip(), user_agent()))
    return None if err else token

def find_session(token, pending:bool=False):
    if not token:
        return None
    rows, err = sql.universel_db_query("""
        SELECT s.id, s.account_id, s.last_seen, a.email, a.role FROM account_session s JOIN account a ON a.id = s.account_id
        WHERE s.token_hash = %s AND s.pending = %s AND s.expires > %s
    """, False, (token_hash(token), pending, now()))
    return None if err or not rows else rows[0]

def delete_session(token):
    if token:
        sql.insert_query("DELETE FROM account_session WHERE token_hash = %s", (token_hash(token),))

def delete_sessions(account_id:int, keep_id=None):
    sql.insert_query("DELETE FROM account_session WHERE account_id = %s AND id != %s", (account_id, keep_id or 0))


def is_https() -> bool:
    return request.is_secure or request.headers.get("X-Forwarded-Proto") == "https"

def set_cookie(response, token:str, pending:bool=False):
    max_age = PENDING_MINUTES * 60 if pending else SESSION_DAYS * 86400
    response.set_cookie(COOKIE, token, max_age=max_age, httponly=True, samesite="Lax", secure=is_https())

def clear_cookie(response):
    response.delete_cookie(COOKIE, httponly=True, samesite="Lax", secure=is_https())


def current_user():
    """The account of the session cookie, None without a valid session. A session used again after
    an hour is extended, so it only runs out after 90 days without use."""
    token = request.cookies.get(COOKIE)
    session = find_session(token)
    if session is None:
        return None
    if session["last_seen"] < now() - timedelta(hours=1):
        sql.insert_query("UPDATE account_session SET last_seen = %s, expires = %s, ip = %s, user_agent = %s WHERE id = %s",
            (now(), now() + timedelta(days=SESSION_DAYS), client_ip(), user_agent(), session["id"]))
        @after_this_request
        def renew_cookie(response):
            set_cookie(response, token)
            return response
    return User(session["account_id"], session["email"], session["role"], session["id"])


def log_event(event:str, email:str, account_id=None):
    """event: login, failed, totp_failed, totp_setup, logout, password"""
    sql.insert_query("INSERT INTO auth_log (time, event, account_id, email, ip, user_agent) VALUES (%s, %s, %s, %s, %s, %s)",
        (now(), event, account_id, email[:254], client_ip(), user_agent()))

def too_many_failures(email:str) -> bool:
    rows, err = sql.universel_db_query("""
        SELECT COALESCE(SUM(email = %s), 0) AS by_email, COALESCE(SUM(ip = %s), 0) AS by_ip FROM auth_log
        WHERE event IN ('failed', 'totp_failed') AND time > %s
    """, False, (email, client_ip(), now() - FAILED_WINDOW))
    if err:
        return True
    return rows[0]["by_email"] >= MAX_FAILED_EMAIL or rows[0]["by_ip"] >= MAX_FAILED_IP

def clean_up():
    """Expired sessions and login events older than a year."""
    sql.insert_query("DELETE FROM account_session WHERE expires < %s", (now(),))
    sql.insert_query("DELETE FROM auth_log WHERE time < %s", (now() - timedelta(days=365),))
