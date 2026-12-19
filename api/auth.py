from flask import request, jsonify, make_response
import sql.sql as sql
from datetime import datetime, timezone, timedelta
from scripts.func import hash_in, create_post_response, generate_confirmation_code
from scripts.user_setup import set_up_user
from user.user import Admin, Member
from config import Config
from api import api

@api.route("login", methods = ['POST'])
def api_login():
    if request.method == 'POST':
        # nur eine gültige Session zählt, isauth allein bleibt auch nach abgelaufener Session oder neuer DB stehen
        user, _ = set_up_user(request, make_response(""))
        if user.rank != 'client':
            return jsonify(create_post_response('error', 'already logged in', '/')), 400
        
        code = generate_confirmation_code(10)
        # if not current_app.config['LOGIN_OPEN']:
        #     return jsonify(create_post_response('error', 'login geschlossen', '/')), 503

        # extract data from json form
        try:
            data = request.get_json()
            current_email = data['e-mail']
            current_password = data['password']
        except:
            sql.insert_log(time=datetime.now(timezone.utc), kind="WARN", status="login failed", mas="could not extract data from json in api_login; code:" + code)
            return jsonify(create_post_response('error', 'login failed ' + code, '/login')), 400

        # suchen nach email in email db, möchten keinen err provozieren
        found_email, found_password_hash, found_err = sql.search_for_user_email(current_email)

        # keine email gefunden
        if found_err:
            sql.insert_log(time=datetime.now(timezone.utc), kind="WARN", status="login failed", mas="email not found in db in api_login; code:" + code)
            return jsonify(create_post_response('error', 'login failed ' + code, '/login')), 400

        id, a_err = sql.get_id('admin', found_email)
        if not a_err:
            # sql.insert_log(time=datetime.now(timezone.utc), kind="WARN", status="login failed", mas="admin key error in api_login with admin-error " + str(a_err) + "; code:" + code)
            # return jsonify(create_post_response('error', 'id error on admin ' + code, '/login')), 400
            if hash_in(current_password + Config.SALT) == found_password_hash:
                # send flag mail
                temp_admin = Admin(id=id, email=found_email)
                temp_admin.ip_adress = request.access_route[0]
                temp_cookie = temp_admin.create_admin_session()
                temp_admin.key = sql.get_admin_key(id)
                # temp_admin.send_warning_email()
                sql.init_query("Update adminveri SET active = 1 where id = %s and veri = %s", (id, temp_admin.key))
                resp = jsonify(create_post_response('ok', 'erfolgreicher login', '/', temp_cookie))
                resp.set_cookie('bv_user', temp_cookie, samesite='Strict', expires=datetime.now() + timedelta(days=90), httponly=True)
                resp.set_cookie(Config.ADMIN_KEY, temp_admin.key, samesite='Strict', expires=datetime.now() + timedelta(days=90), httponly=True)
                resp.set_cookie('isauth', 'true', samesite='Strict', expires=datetime.now() + timedelta(days=90), httponly=True)
                return resp, 200
            else:
                # sql.insert_blocked_ip(request.access_route[0], datetime.now(timezone.utc))
                sql.insert_log(time=datetime.now(timezone.utc), kind="WARN", status="login failed", mas="admin login failed in api_login hash or key or status not matching; code:" + code)
                return jsonify(create_post_response('error', 'login failed ' + code, url='/login')), 400 
        id, err = sql.get_id('member', found_email)
        if err:
            # kein id gefunden, obwohl email gefunden wurde, das sollte nicht passieren
            return jsonify(create_post_response('error', 'login failed (667)', '/login')), 400
        if hash_in(current_password + Config.SALT) == found_password_hash:
            temp_member = Member(id=id)
            temp_member.ip = request.access_route[0]
            temp_cookie = temp_member.create_session('M')
            sql.insert_general_member_session_id_table(id, temp_cookie, request.access_route[0], datetime.now(timezone.utc))
            resp = jsonify(create_post_response('ok', 'login successful', '/profile', temp_cookie))
            resp.set_cookie('bv_user', temp_cookie, samesite='Strict', expires=datetime.now() + timedelta(days=90))
            resp.set_cookie('isauth', 'true', samesite='Strict', expires=datetime.now() + timedelta(days=90), httponly=True)
            return resp, 200
        else:
            return jsonify(create_post_response('error', 'login failed', '/login')), 400
