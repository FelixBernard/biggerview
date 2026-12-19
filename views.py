import flask
from datetime import datetime, timezone
from flask import request, render_template, send_from_directory, abort, redirect, url_for
from scripts import auth
from scripts.auth import current_user
from scripts.func import generate_confirmation_code
from sql.sql import insert_log

views = flask.Blueprint(__name__, "views")

def page(template:str):
    """Page for logged-in users only, the others go to the login."""
    user = current_user()
    if user is None:
        return redirect(url_for("views.login"))
    return render_template(template, user=user)

def admin_page(template:str):
    """Answers 404 to everyone but admins, so the page does not show that it exists."""
    user = current_user()
    if user is None or user.role != "admin":
        abort(404)
    return render_template(template, user=user)

@views.route("/")
def main():
    return page("main/index.html")

@views.route("/today")
def today():
    return page("main/today.html")

@views.route("/eat")
def eat():
    return page("main/eat.html")

@views.route("/sleep")
def sleep():
    return page("main/sleep.html")

@views.route("/skills")
def skills():
    return page("main/skills.html")

@views.route("/skills/<int:skill_id>")
def skill(skill_id):
    return page("main/skill.html")

@views.route("/analysis")
def analysis():
    return page("main/analysis.html")

@views.route("/profile")
def profile():
    return page("main/profile.html")

@views.route("/login")
def login():
    if current_user() is not None:
        return redirect(url_for("views.main"))
    return render_template("auth/login.html")

@views.route("/logout")
def logout():
    token = request.cookies.get(auth.COOKIE)
    session = auth.find_session(token)
    if session:
        auth.log_event("logout", session["email"], session["account_id"])
    auth.delete_session(token)
    response = redirect(url_for("views.login"))
    auth.clear_cookie(response)
    return response

@views.route("/admin")
def admin():
    return admin_page("admin/admin.html")

@views.route("/log")
def secret():
    code = generate_confirmation_code(10)
    insert_log(time=datetime.now(timezone.utc), kind="INFO", status="precheck", mas="secret page accessed {ip: " + request.access_route[0] + ", cf-ip: " + str(request.headers.get('Cf-Connecting-Ip')) + "}, code: " + code)
    response = admin_page("admin/log.html")
    insert_log(time=datetime.now(timezone.utc), kind="INFO", status="passed", mas="secret page accessed {ip: " + request.access_route[0] + ", cf-ip: " + str(request.headers.get('Cf-Connecting-Ip')) + "} as admin with code: " + code)
    return response

@views.route("/static/js/admin/<path>")
def admin_route(path):
    user = current_user()
    if user is None or user.role != "admin":
        abort(404)
    return send_from_directory('static/js/admin', path)

@views.route('/<path:path>')
def catch_all(path):
    abort(404)
