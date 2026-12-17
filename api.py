from flask import Blueprint, request, jsonify, make_response, abort
import sql.sql as sql
from datetime import datetime, timezone, timedelta
from scripts.func import hash_in, create_post_response, generate_confirmation_code
from user.user import Admin, Member
from scripts.user_setup import set_up_user
from config import Config

api = Blueprint(__name__, "api")

@api.route("login", methods = ['POST'])
def api_login():
    if request.method == 'POST':
        if request.cookies.get('isauth') == 'true':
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
                sql.init_query(f"Update adminveri SET active = 1 where id = '{id}' and veri = '{temp_cookie}'")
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
            temp_member = Member()
            temp_member.ip_adress = request.access_route[0]
            temp_cookie = temp_member.create_member_session_id()
            sql.insert_general_member_session_id_table(id, temp_cookie, request.access_route[0], datetime.now(timezone.utc))
            resp = jsonify(create_post_response('ok', 'login successful', '/profile', temp_cookie))
            resp.set_cookie('bv_user', temp_cookie, samesite='Strict', expires=datetime.now() + timedelta(days=90))
            resp.set_cookie('isauth', 'true', samesite='Strict', expires=datetime.now() + timedelta(days=90), httponly=True)
            return resp, 200
        else:
            return jsonify(create_post_response('error', 'login failed', '/login')), 400

@api.route("admin/log", methods = ['POST'])
def api_log():
    if request.method == 'POST':
        temp_user, response = set_up_user(request, make_response(""))
        if temp_user.rank == 'admin':
            try:
                data = request.get_json()
                offset = int(data['offset'])
                liste, err = sql.return_show_all("log", 50, offset*50, "order by time desc")
                masg = {
                    "primary_key": "time",
                    "datas": liste
                }
                if err:
                    return jsonify(create_post_response('err', masg)), 400
                return jsonify(create_post_response('ok', masg)), 200
            except:
                # sql.insert_log(datetime.now(timezone.utc), 'api_log', 'err', 'Es konnte keine datenbank gefunden werden')
                liste = []
                return jsonify(create_post_response('err', liste)), 403
        else:
            abort(404)

@api.route("admin/requests", methods = ['POST'])
def api_request():
    if request.method == 'POST':
        temp_user, response = set_up_user(request, make_response(""))
        if temp_user.rank == 'admin':
            try:
                liste, err = sql.universel_db_query("select useragent, count(useragent) as count from requestlog group by useragent having count > 1 order by count desc", False)
                masg = {
                    "datas": liste
                }
                if err:
                    return jsonify(create_post_response('err with query', masg)), 400
                return jsonify(create_post_response('ok', masg)), 200
            except Exception as e:
                # sql.insert_log(datetime.now(timezone.utc), 'api_log', 'err', 'Es konnte keine datenbank gefunden werden')
                liste = []
                return jsonify(create_post_response('err' + str(e), liste)), 403
        else:
            abort(404)


@api.route("admin/activity", methods = ['POST'])
def api_activity():
    if request.method == 'POST':
        temp_user, response = set_up_user(request, make_response(""))
        if temp_user.rank == 'admin':
            try:
                liste, err = sql.universel_db_query("""
                    SELECT DATE_FORMAT(STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f'), '%Y-%m-%d %H:00:00') AS hour, COUNT(*) AS request_count 
                    FROM requestlog 
                    WHERE STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f') >= DATE_SUB(NOW(), INTERVAL 7 DAY) 
                    GROUP BY hour 
                    ORDER BY hour
                """, False)
                masg = {
                    "datas": liste
                }
                if err:
                    return jsonify(create_post_response('err with query', masg)), 400
                return jsonify(create_post_response('ok', masg)), 200
            except Exception as e:
                # sql.insert_log(datetime.now(timezone.utc), 'api_log', 'err', 'Es konnte keine datenbank gefunden werden')
                liste = []
                return jsonify(create_post_response('err' + str(e), liste)), 403
        else:
            abort(404)

@api.route("diary", methods = ['POST'])
def api_diary():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    try:
        offset = int(request.get_json()['offset'])
    except (TypeError, KeyError, ValueError):
        return jsonify(create_post_response('err', 'offset fehlt')), 400
    liste, err = sql.universel_db_query("SELECT date, diarytext, flags, sleepid, eatid FROM diary where user_id = %s order by date desc limit 50 offset %s", True, (temp_user.id, offset*50))
    if err:
        return jsonify(create_post_response('err', [])), 500
    for entry in liste[1:]:
        entry['date'] = entry['date'].strftime('%a, %d.%m.%Y')
    masg = {
        "primary_key": "date",
        "datas": liste
    }
    return jsonify(create_post_response('ok', masg)), 200

@api.route("today", methods = ['POST'])
def api_today():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    err = sql.insert_diary(date=datetime.now().date(), user_id=temp_user.id, diarytext="Heute", flags="none", sleepid=1, eatid=1)
    if err:
        return jsonify(create_post_response('err', [])), 400
    return jsonify(create_post_response('ok', [])), 200

@api.route('update_diary', methods=['POST'])
def update_diary():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    data = request.get_json()
    entry_id = datetime.strptime(data.get('id'), "%a, %d.%m.%Y").date()
    field = data.get('field')
    value = data.get('value')
    # Nur bestimmte Spalten dürfen geändert werden, date ist Teil des Primary Keys
    allowed_fields = ['diarytext', 'flags', 'sleepid', 'eatid']
    if field not in allowed_fields:
        return jsonify({"status": "err", "msg": "Ungültiges Feld"}), 400

    err = sql.insert_query(f"UPDATE diary SET {field} = %s WHERE date = %s AND user_id = %s", (value, entry_id, temp_user.id))
    if err:
        return jsonify({"status": "err"}), 500
    return jsonify({"status": "ok"})

@api.route('add_all', methods=['POST'])
def add_all():
    """Legt alle fehlenden Tage vom letzten Eintrag bis heute an."""
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    last, err = sql.universel_db_query("SELECT max(date) AS last FROM diary WHERE user_id = %s", False, (temp_user.id,))
    if err:
        return jsonify({"status": "err"}), 500

    today = datetime.now().date()
    day = last[0]['last'] + timedelta(days=1) if last[0]['last'] else today
    while day <= today:
        err = sql.insert_query("INSERT IGNORE INTO diary VALUES (%s, %s, 'Heute', 'none', 1, 1)", (temp_user.id, day))
        if err:
            return jsonify({"status": "err"}), 500
        day += timedelta(days=1)
    return jsonify({"status": "ok"})
