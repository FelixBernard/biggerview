from flask import Blueprint, request, jsonify, make_response, abort
import sql.sql as sql
from datetime import datetime, timezone, timedelta
from scripts.func import hash_in, create_post_response, generate_confirmation_code
from user.user import Admin, Member
from scripts.user_setup import set_up_user
from scripts import analysis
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
    liste, err = sql.universel_db_query("SELECT date, diarytext, flags FROM diary where user_id = %s order by date desc limit 50 offset %s", False, (temp_user.id, offset*50))
    if err:
        return jsonify(create_post_response('err', [])), 500
    return jsonify(create_post_response('ok', {"datas": to_json_rows(liste)})), 200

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
    try:
        date = read_date(data)
    except (TypeError, KeyError, ValueError):
        return jsonify({"status": "err", "msg": "Ungültiges Datum"}), 400
    field = data.get('field')
    value = data.get('value')
    # Nur bestimmte Spalten dürfen geändert werden, date ist Teil des Primary Keys
    allowed_fields = ['diarytext', 'flags']
    if field not in allowed_fields:
        return jsonify({"status": "err", "msg": "Ungültiges Feld"}), 400

    err = sql.insert_query(f"UPDATE diary SET {field} = %s WHERE date = %s AND user_id = %s", (value, date, temp_user.id))
    if err:
        return jsonify({"status": "err"}), 500
    return jsonify({"status": "ok"})

@api.route('delete_diary', methods=['POST'])
def delete_diary():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    try:
        date = read_date(request.get_json())
    except (TypeError, KeyError, ValueError):
        return jsonify({"status": "err", "msg": "Ungültiges Datum"}), 400
    if sql.insert_query("DELETE FROM diary WHERE date = %s AND user_id = %s", (date, temp_user.id)):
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

'''
Tracking
'''

# Feldname -> Typ. (min, max) heißt int in diesem Bereich
NIGHT_FIELDS = {
    "bedtime": "time",
    "waketime": "time",
    "latency": "int",
    "wakeups": "int",
    "quality": (1, 10),
    "rested": (1, 10),
    "location": "text",
    "note": "text",
}

DAY_FIELDS = {
    "mood": (1, 10),
    "energy": (1, 10),
    "stress": (1, 10),
    "weight": "float",
    "sport_minutes": "int",
    "sport_kind": "text",
    "sport_end": "time",
    "caffeine": "int",
    "last_caffeine": "time",
    "alcohol": "int",
    "nap_minutes": "int",
    "sick": "bool",
    "note": "text",
}

FOOD_FIELDS = {
    "time": "time",
    "food": "text",
    "size": (1, 3),
    "tags": "text",
}

def parse_fields(data:dict, fields:dict) -> dict:
    """Wandelt die Formularwerte in DB-Werte um, leere Felder werden NULL. Wirft ValueError."""
    values = {}
    for name, kind in fields.items():
        raw = data.get(name)
        if raw is None or raw == '':
            values[name] = None
        elif kind == "time":
            values[name] = datetime.strptime(raw, "%H:%M").time()
        elif kind == "text":
            values[name] = str(raw).strip()
        elif kind == "bool":
            values[name] = bool(raw)
        elif kind == "float":
            values[name] = float(raw)
        else:
            low, high = kind if isinstance(kind, tuple) else (0, None)
            value = int(raw)
            if value < low or (high is not None and value > high):
                raise ValueError(f"{name} muss zwischen {low} und {high} liegen")
            values[name] = value
    return values

def to_json_value(value):
    if isinstance(value, timedelta):  # mysql gibt TIME als timedelta zurück
        minutes = int(value.total_seconds()) // 60
        return f"{minutes // 60:02d}:{minutes % 60:02d}"
    if isinstance(value, datetime):
        return value.strftime("%H:%M")
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value

def to_json_rows(rows:list) -> list:
    return [{key: to_json_value(value) for key, value in row.items()} for row in rows]

def upsert(table:str, user_id:int, date, values:dict):
    columns = ["user_id", "date"] + list(values)
    updates = ", ".join(f"{col} = VALUES({col})" for col in values)
    query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))}) ON DUPLICATE KEY UPDATE {updates}"
    return sql.insert_query(query, (user_id, date, *values.values()))

def read_date(data:dict):
    return datetime.strptime(data['date'], "%Y-%m-%d").date()

@api.route("track/get", methods=['POST'])
def track_get():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    try:
        date = read_date(request.get_json())
    except (TypeError, KeyError, ValueError):
        return jsonify(create_post_response('err', 'Ungültiges Datum')), 400

    night, err_n = sql.universel_db_query("SELECT * FROM night WHERE user_id = %s AND date = %s", False, (temp_user.id, date))
    day, err_d = sql.universel_db_query("SELECT * FROM day WHERE user_id = %s AND date = %s", False, (temp_user.id, date))
    food, err_f = sql.universel_db_query("SELECT id, time, food, size, tags FROM food WHERE user_id = %s AND date = %s ORDER BY time", False, (temp_user.id, date))
    if err_n or err_d or err_f:
        return jsonify(create_post_response('err', [])), 500
    masg = {
        "night": to_json_rows(night)[0] if night else {},
        "day": to_json_rows(day)[0] if day else {},
        "food": to_json_rows(food)
    }
    return jsonify(create_post_response('ok', masg)), 200

@api.route("track/night", methods=['POST'])
def track_night():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    data = request.get_json()
    try:
        date = read_date(data)
        values = parse_fields(data, NIGHT_FIELDS)
    except (TypeError, KeyError, ValueError) as e:
        return jsonify(create_post_response('err', str(e))), 400

    # Aufwachen ist an date, ins Bett davor: gleicher Tag wenn vor dem Aufwachen, sonst Vortag
    if values["waketime"] is not None:
        values["waketime"] = datetime.combine(date, values["waketime"])
    if values["bedtime"] is not None:
        bedtime = datetime.combine(date, values["bedtime"])
        if values["waketime"] is None or bedtime >= values["waketime"]:
            bedtime -= timedelta(days=1)
        values["bedtime"] = bedtime

    if upsert("night", temp_user.id, date, values):
        return jsonify(create_post_response('err', [])), 500
    return jsonify(create_post_response('ok', [])), 200

@api.route("track/day", methods=['POST'])
def track_day():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    data = request.get_json()
    try:
        date = read_date(data)
        values = parse_fields(data, DAY_FIELDS)
    except (TypeError, KeyError, ValueError) as e:
        return jsonify(create_post_response('err', str(e))), 400

    if upsert("day", temp_user.id, date, values):
        return jsonify(create_post_response('err', [])), 500
    return jsonify(create_post_response('ok', [])), 200

@api.route("track/food", methods=['POST'])
def track_food():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    data = request.get_json()
    try:
        date = read_date(data)
        values = parse_fields(data, FOOD_FIELDS)
    except (TypeError, KeyError, ValueError) as e:
        return jsonify(create_post_response('err', str(e))), 400
    if values["time"] is None or values["food"] is None:
        return jsonify(create_post_response('err', 'Uhrzeit und Essen fehlen')), 400

    err = sql.insert_query("INSERT INTO food (user_id, date, time, food, size, tags) VALUES (%s, %s, %s, %s, %s, %s)",
        (temp_user.id, date, values["time"], values["food"], values["size"], values["tags"]))
    if err:
        return jsonify(create_post_response('err', [])), 500
    return jsonify(create_post_response('ok', [])), 200

@api.route("track/food_delete", methods=['POST'])
def track_food_delete():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    err = sql.insert_query("DELETE FROM food WHERE id = %s AND user_id = %s", (request.get_json().get('id'), temp_user.id))
    if err:
        return jsonify(create_post_response('err', [])), 500
    return jsonify(create_post_response('ok', [])), 200

@api.route("track/night_delete", methods=['POST'])
def track_night_delete():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    try:
        date = read_date(request.get_json())
    except (TypeError, KeyError, ValueError):
        return jsonify(create_post_response('err', 'Ungültiges Datum')), 400
    if sql.insert_query("DELETE FROM night WHERE date = %s AND user_id = %s", (date, temp_user.id)):
        return jsonify(create_post_response('err', [])), 500
    return jsonify(create_post_response('ok', [])), 200

@api.route("track/nights", methods=['POST'])
def track_nights():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    try:
        offset = int(request.get_json()['offset'])
    except (TypeError, KeyError, ValueError):
        return jsonify(create_post_response('err', 'offset fehlt')), 400
    liste, err = sql.universel_db_query("""
        SELECT n.date, n.bedtime, n.waketime, TIMESTAMPDIFF(MINUTE, n.bedtime, n.waketime) - COALESCE(n.latency, 0) AS sleep_minutes,
            n.latency, n.wakeups, n.quality, n.rested, n.location,
            (SELECT max(f.time) FROM food f WHERE f.user_id = n.user_id AND f.date = DATE_SUB(n.date, INTERVAL 1 DAY)) AS last_food
        FROM night n WHERE n.user_id = %s ORDER BY n.date DESC LIMIT 50 OFFSET %s
    """, False, (temp_user.id, offset*50))
    if err:
        return jsonify(create_post_response('err', [])), 500
    return jsonify(create_post_response('ok', {"datas": to_json_rows(liste)})), 200

@api.route("track/analysis", methods=['POST'])
def track_analysis():
    temp_user, response = set_up_user(request, make_response(""))
    if temp_user.rank == 'client':
        abort(401)
    nights, err_n = sql.universel_db_query("SELECT * FROM night WHERE user_id = %s ORDER BY date", False, (temp_user.id,))
    days, err_d = sql.universel_db_query("SELECT * FROM day WHERE user_id = %s ORDER BY date", False, (temp_user.id,))
    foods, err_f = sql.universel_db_query("SELECT date, time, size, tags FROM food WHERE user_id = %s", False, (temp_user.id,))
    if err_n or err_d or err_f:
        return jsonify(create_post_response('err', [])), 500

    rows, features = analysis.build_rows(nights, days, foods)
    masg = {
        # als Liste, jsonify sortiert sonst die Schlüssel
        "outcomes": list(analysis.OUTCOMES.items()),
        "features": list(features.items()),
        "correlations": analysis.correlations(rows, features),
        "nights": to_json_rows(rows),
        "days": [{"date": day["date"].isoformat(), "weight": day["weight"], "mood": day["mood"], "stress": day["stress"]} for day in days],
    }
    return jsonify(create_post_response('ok', masg)), 200
