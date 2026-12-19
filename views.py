import flask
from flask import request, render_template, abort, redirect, url_for
from scripts import auth
from scripts.auth import current_user

views = flask.Blueprint(__name__, "views")

def page(template:str):
    """Page for logged-in users only, the others go to the login."""
    user = current_user()
    if user is None:
        return redirect(url_for("views.login"))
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
    """Answers 404 to everyone but admins, so the page does not show that it exists."""
    user = current_user()
    if user is None or user.role != "admin":
        abort(404)
    return render_template("admin/admin.html", user=user)

@views.route('/<path:path>')
def catch_all(path):
    abort(404)
