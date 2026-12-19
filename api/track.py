from datetime import datetime, timedelta
import sql.sql as sql
import analysis
from api import api
from api.helpers import ok, err, login_required, json_body, read_date, read_int, parse_fields, to_json_rows, upsert
from api.food import food_rows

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

@api.route("track/get", methods=['POST'])
@login_required
def track_get(user):
    date = read_date(json_body())
    night, err_n = sql.universel_db_query("SELECT * FROM night WHERE user_id = %s AND date = %s", False, (user.id, date))
    day, err_d = sql.universel_db_query("SELECT * FROM day WHERE user_id = %s AND date = %s", False, (user.id, date))
    food, err_f = food_rows("f.user_id = %s AND f.date = %s", (user.id, date))
    if err_n or err_d or err_f:
        return err()
    return ok({
        "night": to_json_rows(night)[0] if night else {},
        "day": to_json_rows(day)[0] if day else {},
        "food": food
    })

@api.route("track/night", methods=['POST'])
@login_required
def track_night(user):
    data = json_body()
    date = read_date(data)
    values = parse_fields(data, NIGHT_FIELDS)

    # waking up is on date, going to bed is before: the same day if earlier than waking up, otherwise the day before
    if values["waketime"] is not None:
        values["waketime"] = datetime.combine(date, values["waketime"])
    if values["bedtime"] is not None:
        bedtime = datetime.combine(date, values["bedtime"])
        if values["waketime"] is None or bedtime >= values["waketime"]:
            bedtime -= timedelta(days=1)
        values["bedtime"] = bedtime

    if upsert("night", user.id, date, values):
        return err()
    return ok()

@api.route("track/day", methods=['POST'])
@login_required
def track_day(user):
    data = json_body()
    if upsert("day", user.id, read_date(data), parse_fields(data, DAY_FIELDS)):
        return err()
    return ok()

@api.route("track/night_delete", methods=['POST'])
@login_required
def track_night_delete(user):
    if sql.insert_query("DELETE FROM night WHERE date = %s AND user_id = %s", (read_date(json_body()), user.id)):
        return err()
    return ok()

@api.route("track/nights", methods=['POST'])
@login_required
def track_nights(user):
    offset = read_int(json_body(), 'offset')
    liste, error = sql.universel_db_query("""
        SELECT n.date, n.bedtime, n.waketime, TIMESTAMPDIFF(MINUTE, n.bedtime, n.waketime) - COALESCE(n.latency, 0) AS sleep_minutes,
            n.latency, n.wakeups, n.quality, n.rested, n.location,
            (SELECT max(f.time) FROM food f WHERE f.user_id = n.user_id AND f.date = DATE_SUB(n.date, INTERVAL 1 DAY)) AS last_food
        FROM night n WHERE n.user_id = %s ORDER BY n.date DESC LIMIT 50 OFFSET %s
    """, False, (user.id, offset*50))
    if error:
        return err()
    return ok({"datas": to_json_rows(liste)})

@api.route("track/analysis", methods=['POST'])
@login_required
def track_analysis(user):
    nights, err_n = sql.universel_db_query("SELECT * FROM night WHERE user_id = %s ORDER BY date", False, (user.id,))
    days, err_d = sql.universel_db_query("SELECT * FROM day WHERE user_id = %s ORDER BY date", False, (user.id,))
    foods, err_f = sql.universel_db_query("""
        SELECT f.date, f.time, f.size, GROUP_CONCAT(fl.name) AS flags
        FROM food f LEFT JOIN food_flag ff ON ff.food_id = f.id LEFT JOIN flag fl ON fl.id = ff.flag_id
        WHERE f.user_id = %s GROUP BY f.id
    """, False, (user.id,))
    diary, err_y = sql.universel_db_query("""
        SELECT d.date, GROUP_CONCAT(fl.name) AS flags
        FROM diary d LEFT JOIN diary_flag df ON df.user_id = d.user_id AND df.date = d.date LEFT JOIN flag fl ON fl.id = df.flag_id
        WHERE d.user_id = %s GROUP BY d.user_id, d.date
    """, False, (user.id,))
    if err_n or err_d or err_f or err_y:
        return err()

    # flag names contain no comma
    for row in foods + diary:
        row["flags"] = row["flags"].split(",") if row["flags"] else []
    rows, features = analysis.build_rows(nights, days, foods, diary)
    return ok({
        # as a list, jsonify would sort the keys otherwise
        "outcomes": list(analysis.OUTCOMES.items()),
        "features": list(features.items()),
        "correlations": analysis.correlations(rows, features, analysis.OUTCOMES),
        "nights": to_json_rows(rows),
        "days": [{"date": day["date"].isoformat(), "weight": day["weight"], "mood": day["mood"], "stress": day["stress"]} for day in days],
    })
