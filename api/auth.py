from flask import request
import sql.sql as sql
from scripts import auth, totp
from api import api
from api.helpers import ok, err, json_body

TOO_MANY = "Zu viele Fehlversuche, versuch es in 15 Minuten noch mal"

def logged_in(account):
    token = auth.create_session(account["id"])
    if token is None:
        return err("Login fehlgeschlagen", 500)
    sql.insert_query("UPDATE account SET last_login = %s WHERE id = %s", (auth.now(), account["id"]))
    auth.log_event("login", account["email"], account["id"])
    response, status = ok({"url": "/"})
    auth.set_cookie(response, token)
    return response, status

@api.route("login", methods=['POST'])
def api_login():
    data = json_body()
    email = str(data.get("email") or "").strip().lower()[:254]
    password = str(data.get("password") or "")[:1024]
    if not email or not password:
        return err("E-Mail und Passwort eingeben", 400)
    if auth.too_many_failures(email):
        return err(TOO_MANY, 429)
    account = sql.get_account_by_email(email)
    if not auth.check_password(account["password"] if account else auth.DUMMY_HASH, password) or account is None:
        auth.log_event("failed", email, account and account["id"])
        return err("E-Mail oder Passwort falsch", 400)
    auth.delete_session(request.cookies.get(auth.COOKIE))
    if auth.needs_rehash(account["password"]):
        sql.insert_query("UPDATE account SET password = %s WHERE id = %s", (auth.hash_password(password), account["id"]))
    if account["role"] != "admin":
        return logged_in(account)

    # admins also need the code from their authenticator app
    token = auth.create_session(account["id"], pending=True)
    if token is None:
        return err("Login fehlgeschlagen", 500)
    if account["totp_step"] is not None:
        response, status = ok({"step": "totp"})
    else:
        secret = account["totp_secret"] or totp.new_secret()
        if account["totp_secret"] is None:
            sql.insert_query("UPDATE account SET totp_secret = %s WHERE id = %s", (secret, account["id"]))
        uri = totp.uri(secret, account["email"])
        response, status = ok({"step": "totp_setup", "secret": secret, "uri": uri, "qr": totp.qr_svg(uri)})
    auth.set_cookie(response, token, pending=True)
    return response, status

@api.route("login/totp", methods=['POST'])
def api_login_totp():
    token = request.cookies.get(auth.COOKIE)
    session = auth.find_session(token, pending=True)
    if session is None:
        return err("Die Anmeldung ist abgelaufen, geh zurück und gib dein Passwort noch mal ein", 401)
    account = sql.get_account(session["account_id"])
    if account is None or account["totp_secret"] is None:
        return err("Login fehlgeschlagen", 500)
    if auth.too_many_failures(account["email"]):
        auth.delete_session(token)
        return err(TOO_MANY, 429)
    step = totp.verify(account["totp_secret"], str(json_body().get("code") or ""), account["totp_step"])
    if step is None:
        auth.log_event("totp_failed", account["email"], account["id"])
        return err("Der Code stimmt nicht", 400)
    # the step is stored, so the same code cannot log in a second time
    sql.insert_query("UPDATE account SET totp_step = %s WHERE id = %s", (step, account["id"]))
    if account["totp_step"] is None:
        auth.log_event("totp_setup", account["email"], account["id"])
    auth.delete_session(token)
    return logged_in(account)

@api.route("logout", methods=['POST'])
def api_logout():
    token = request.cookies.get(auth.COOKIE)
    session = auth.find_session(token)
    if session:
        auth.log_event("logout", session["email"], session["account_id"])
    auth.delete_session(token)
    response, status = ok({"url": "/login"})
    auth.clear_cookie(response)
    return response, status
