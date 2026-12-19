import flask
from datetime import datetime, timezone
from flask import request, render_template, make_response, send_from_directory, abort, redirect, url_for
from scripts.user_setup import set_up_user
from scripts.func import generate_confirmation_code
from config import Config
from sql.sql import insert_log, delete_user_session
from user.user import Admin

views = flask.Blueprint(__name__, "views")

def page(template:str):
    """Page for logged-in users only, the others go to the login."""
    tmp_user, response = set_up_user(request, make_response(""))
    if tmp_user.rank == "client":
        return redirect(url_for("views.login"))
    response.set_data(render_template(template, user=tmp_user))
    return response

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
    insert_log(time=datetime.now(timezone.utc), kind="INFO", status="precheck", mas="login secret page accessed {ip: " + request.access_route[0] + ", cf-ip: " + str(request.headers.get('Cf-Connecting-Ip')) + "}")
    tmp_user, response = set_up_user(request, make_response(""))
    response.set_data(render_template("auth/login.html", user=tmp_user))
    return response

@views.route("/logout")
def logout():
    tmp_user, _ = set_up_user(request, make_response(""))
    if tmp_user.rank != "client":
        delete_user_session(tmp_user.rank, request.cookies.get("bv_user"))
    response = redirect(url_for("views.login"))
    for name in ("bv_user", "isauth", Config.ADMIN_KEY):
        response.delete_cookie(name)
    return response

@views.route("/admin")
def admin():
    tmp_user, response = set_up_user(request, make_response(""))
    if tmp_user.rank == "admin" and type(tmp_user) == Admin:
        response.set_data(render_template("admin/admin.html", user=tmp_user))
        return response
    else:
        abort(404)

@views.route("/log")
def secret():
    code = generate_confirmation_code(10)
    insert_log(time=datetime.now(timezone.utc), kind="INFO", status="precheck", mas="secret page accessed {ip: " + request.access_route[0] + ", cf-ip: " + str(request.headers.get('Cf-Connecting-Ip')) + "}, code: " + code)
    tmp_user, response = set_up_user(request, make_response(""))
    if tmp_user.rank != "admin":
        abort(404)
    response.set_data(render_template("admin/log.html", user=tmp_user))
    insert_log(time=datetime.now(timezone.utc), kind="INFO", status="passed", mas="secret page accessed {ip: " + request.access_route[0] + ", cf-ip: " + str(request.headers.get('Cf-Connecting-Ip')) + "} as admin with code: " + code)
    return response

@views.route("/static/js/admin/<path>")
def admin_route(path):
    if request.cookies.get(Config.ADMIN_KEY) != None:
        return send_from_directory('static/js/admin', path)
    abort(404)

@views.route('/<path:path>')
def catch_all(path):
    abort(404)
