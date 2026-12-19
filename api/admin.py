import secrets
from datetime import timedelta
import sql.sql as sql
from scripts import auth
from api import api
from api.helpers import BadInput, ok, err, admin_required, json_body, read_int, to_utc

ROLES = ("member", "admin")

def session_rows(rows:list, current_id:int) -> list:
    return [{
        "id": row["id"],
        "email": row["email"],
        "created": to_utc(row["created"]),
        "last_seen": to_utc(row["last_seen"]),
        "ip": row["ip"],
        "user_agent": row["user_agent"],
        "current": row["id"] == current_id,
    } for row in rows]

@api.route("admin/overview", methods=['POST'])
@admin_required
def api_admin_overview(user):
    accounts, err_accounts = sql.universel_db_query("SELECT id, email, role, totp_step IS NOT NULL AS totp, created, last_login FROM account ORDER BY id", False)
    entries, err_entries = sql.universel_db_query("""
        SELECT user_id, COUNT(*) AS n, MAX(date) AS last FROM (
            SELECT user_id, date FROM diary UNION ALL SELECT user_id, date FROM night UNION ALL SELECT user_id, date FROM day
            UNION ALL SELECT user_id, date FROM food UNION ALL SELECT s.user_id, l.date FROM skill_log l JOIN skill s ON s.id = l.skill_id
        ) AS entries GROUP BY user_id
    """, False)
    sessions, err_sessions = sql.universel_db_query("""
        SELECT s.id, a.email, s.created, s.last_seen, s.ip, s.user_agent FROM account_session s JOIN account a ON a.id = s.account_id
        WHERE s.pending = false AND s.expires > %s ORDER BY s.last_seen DESC
    """, False, (auth.now(),))
    failed, err_failed = sql.universel_db_query("SELECT COUNT(*) AS n FROM auth_log WHERE event IN ('failed', 'totp_failed') AND time > %s", False, (auth.now() - timedelta(days=1),))
    database, err_database = sql.universel_db_query("SELECT VERSION() AS version, (SELECT SUM(data_length + index_length) FROM information_schema.tables WHERE table_schema = DATABASE()) AS size", False)
    if err_accounts or err_entries or err_sessions or err_failed or err_database:
        return err()
    by_user = {row["user_id"]: row for row in entries}
    return ok({
        "accounts": [{
            "id": row["id"],
            "email": row["email"],
            "role": row["role"],
            "totp": bool(row["totp"]),
            "created": to_utc(row["created"]),
            "last_login": to_utc(row["last_login"]),
            "entries": by_user.get(row["id"], {}).get("n", 0),
            "last_entry": by_user[row["id"]]["last"].isoformat() if row["id"] in by_user else None,
            "self": row["id"] == user.id,
        } for row in accounts],
        "sessions": session_rows(sessions, user.session_id),
        "failed_24h": failed[0]["n"],
        "database": {"version": database[0]["version"], "size": int(database[0]["size"] or 0)},
    })

@api.route("admin/events", methods=['POST'])
@admin_required
def api_admin_events(user):
    data = json_body()
    offset = read_int(data, "offset")
    only_failed = "AND event IN ('failed', 'totp_failed')" if data.get("failed") else ""
    rows, error = sql.universel_db_query(f"SELECT time, event, email, ip, user_agent FROM auth_log WHERE true {only_failed} ORDER BY id DESC LIMIT 50 OFFSET %s", False, (offset * 50,))
    if error:
        return err()
    for row in rows:
        row["time"] = to_utc(row["time"])
    return ok({"events": rows})


def other_account(user, data:dict):
    """The account the admin wants to change. The own account only changes on /profile, so there is always an admin left."""
    account = sql.get_account(read_int(data, "id"))
    if account is None:
        raise BadInput("Dieses Konto gibt es nicht")
    if account["id"] == user.id:
        raise BadInput("Dein eigenes Konto änderst du unter Profil")
    return account

def new_password(account, event:str):
    password = secrets.token_urlsafe(12)
    if sql.insert_query("UPDATE account SET password = %s WHERE id = %s", (auth.hash_password(password), account["id"])):
        return err("Speichern fehlgeschlagen")
    auth.delete_sessions(account["id"])
    auth.log_event(event, account["email"], account["id"])
    return ok({"password": password})

@api.route("admin/account_create", methods=['POST'])
@admin_required
def api_admin_account_create(user):
    data = json_body()
    email = str(data.get("email") or "").strip().lower()
    role = data.get("role")
    if "@" not in email or len(email) > 254 or role not in ROLES:
        raise BadInput("E-Mail und Rolle angeben")
    if sql.get_account_by_email(email):
        raise BadInput("Diese E-Mail hat schon ein Konto")
    password = secrets.token_urlsafe(12)
    if auth.create_account(email, password, role):
        return err("Speichern fehlgeschlagen")
    auth.log_event("created", email, sql.get_account_by_email(email)["id"])
    return ok({"password": password})

@api.route("admin/account_role", methods=['POST'])
@admin_required
def api_admin_account_role(user):
    data = json_body()
    account = other_account(user, data)
    if data.get("role") not in ROLES:
        raise BadInput("Unbekannte Rolle")
    # a new admin logs in again with the authenticator app, a former admin loses the admin session
    if sql.insert_query("UPDATE account SET role = %s, totp_secret = NULL, totp_step = NULL WHERE id = %s", (data["role"], account["id"])):
        return err()
    auth.delete_sessions(account["id"])
    auth.log_event("role", account["email"], account["id"])
    return ok()

@api.route("admin/account_password", methods=['POST'])
@admin_required
def api_admin_account_password(user):
    return new_password(other_account(user, json_body()), "password_reset")

@api.route("admin/account_totp", methods=['POST'])
@admin_required
def api_admin_account_totp(user):
    account = other_account(user, json_body())
    if sql.insert_query("UPDATE account SET totp_secret = NULL, totp_step = NULL WHERE id = %s", (account["id"],)):
        return err()
    auth.delete_sessions(account["id"])
    auth.log_event("totp_reset", account["email"], account["id"])
    return ok()

@api.route("admin/account_logout", methods=['POST'])
@admin_required
def api_admin_account_logout(user):
    account = other_account(user, json_body())
    auth.delete_sessions(account["id"])
    auth.log_event("logout_all", account["email"], account["id"])
    return ok()

@api.route("admin/account_delete", methods=['POST'])
@admin_required
def api_admin_account_delete(user):
    account = other_account(user, json_body())
    if sql.delete_account(account["id"]):
        return err("Löschen fehlgeschlagen")
    auth.log_event("deleted", account["email"], account["id"])
    return ok()

@api.route("admin/session_delete", methods=['POST'])
@admin_required
def api_admin_session_delete(user):
    session_id = read_int(json_body(), "id")
    if session_id == user.session_id:
        raise BadInput("Das ist diese Sitzung, dafür gibt es Abmelden im Profil")
    if sql.insert_query("DELETE FROM account_session WHERE id = %s", (session_id,)):
        return err()
    return ok()
