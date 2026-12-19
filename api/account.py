import sql.sql as sql
from scripts import auth
from api import api
from api.helpers import ok, err, login_required, json_body, read_int

def to_utc(value):
    return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value else None

@api.route("account", methods=['POST'])
@login_required
def api_account(user):
    account = sql.get_account(user.id)
    sessions, error = sql.universel_db_query("SELECT id, created, last_seen, ip, user_agent FROM account_session WHERE account_id = %s AND pending = false ORDER BY last_seen DESC", False, (user.id,))
    if account is None or error:
        return err()
    return ok({
        "email": account["email"],
        "role": account["role"],
        "totp": account["totp_step"] is not None,
        "created": to_utc(account["created"]),
        "sessions": [{
            "id": session["id"],
            "created": to_utc(session["created"]),
            "last_seen": to_utc(session["last_seen"]),
            "ip": session["ip"],
            "user_agent": session["user_agent"],
            "current": session["id"] == user.session_id,
        } for session in sessions],
    })

@api.route("account/password", methods=['POST'])
@login_required
def api_account_password(user):
    data = json_body()
    current = str(data.get("current") or "")
    new = str(data.get("new") or "")
    account = sql.get_account(user.id)
    if account is None or not auth.check_password(account["password"], current):
        return err("Das aktuelle Passwort stimmt nicht", 400)
    if not auth.MIN_PASSWORD <= len(new) <= 1024:
        return err(f"Das neue Passwort braucht mindestens {auth.MIN_PASSWORD} Zeichen", 400)
    if sql.insert_query("UPDATE account SET password = %s WHERE id = %s", (auth.hash_password(new), user.id)):
        return err("Speichern fehlgeschlagen")
    auth.delete_sessions(user.id, keep_id=user.session_id)
    auth.log_event("password", user.email, user.id)
    return ok()

@api.route("account/session_delete", methods=['POST'])
@login_required
def api_account_session_delete(user):
    session_id = read_int(json_body(), "id")
    if session_id == user.session_id:
        return err("Das ist diese Sitzung, dafür gibt es Abmelden", 400)
    if sql.insert_query("DELETE FROM account_session WHERE id = %s AND account_id = %s", (session_id, user.id)):
        return err()
    return ok()
