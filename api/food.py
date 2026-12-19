from datetime import datetime, timedelta
import sql.sql as sql
from api import api
from api.helpers import ok, err, login_required, json_body, read_date, read_int, parse_fields, to_json_rows, split_ids, BadInput
from api.flags import read_flag_ids, check_flags, replace_links

FOOD_FIELDS = {
    "time": "time",
    "food": "text",
    "size": (1, 3),
}
REQUIRED = ["time", "food"]
DAYS_PER_PAGE = 14


def food_rows(where:str, parameters:tuple, order:str="f.time"):
    """Mahlzeiten mit ihren Flag-ids, gibt (Liste, err) zurück."""
    rows, error = sql.universel_db_query(f"""
        SELECT f.id, f.date, f.time, f.food, f.size, GROUP_CONCAT(ff.flag_id) AS flag_ids
        FROM food f LEFT JOIN food_flag ff ON ff.food_id = f.id
        WHERE {where} GROUP BY f.id ORDER BY {order}, f.id
    """, False, parameters)
    return (None, error) if error else (to_json_rows(split_ids(rows)), False)


@api.route("track/food", methods=['POST'])
@login_required
def track_food(user):
    data = json_body()
    date = read_date(data)
    values = parse_fields(data, FOOD_FIELDS)
    if values["time"] is None or values["food"] is None:
        raise BadInput('Uhrzeit und Essen fehlen')
    flag_ids = read_flag_ids(data)
    check_flags(user.id, "food", flag_ids)
    # food_flag hat kein auto_increment, LAST_INSERT_ID() bleibt also die id der neuen Mahlzeit
    if sql.run_queries([("INSERT INTO food (user_id, date, time, food, size) VALUES (%s, %s, %s, %s, %s)",
            (user.id, date, values["time"], values["food"], values["size"]))]
            + [("INSERT INTO food_flag (food_id, flag_id) VALUES (LAST_INSERT_ID(), %s)", (flag_id,)) for flag_id in flag_ids]):
        return err()
    return ok()

@api.route("track/food_update", methods=['POST'])
@login_required
def track_food_update(user):
    """Ändert ein Feld einer bestehenden Mahlzeit."""
    data = json_body()
    field = data.get("field")
    if field == "date":
        value = read_date(data, "value")
    elif field in FOOD_FIELDS:
        value = parse_fields({field: data.get("value")}, {field: FOOD_FIELDS[field]})[field]
        if value is None and field in REQUIRED:
            raise BadInput('Uhrzeit und Essen dürfen nicht leer sein')
    else:
        raise BadInput("Ungültiges Feld")
    if sql.insert_query(f"UPDATE food SET {field} = %s WHERE id = %s AND user_id = %s", (value, read_int(data, "id"), user.id)):
        return err()
    return ok()

@api.route("track/food_flags", methods=['POST'])
@login_required
def track_food_flags(user):
    """Ersetzt die Flags einer Mahlzeit."""
    data = json_body()
    food_id = read_int(data, "id")
    flag_ids = read_flag_ids(data)
    check_flags(user.id, "food", flag_ids)
    owner, error = sql.universel_db_query("SELECT id FROM food WHERE id = %s AND user_id = %s", False, (food_id, user.id))
    if error:
        return err()
    if not owner:
        raise BadInput("Unbekannte Mahlzeit")
    if sql.run_queries(replace_links("food_flag", {"food_id": food_id}, flag_ids)):
        return err()
    return ok()

@api.route("track/food_delete", methods=['POST'])
@login_required
def track_food_delete(user):
    food_id = read_int(json_body(), "id")
    if sql.run_queries([
        ("DELETE FROM food_flag WHERE food_id IN (SELECT id FROM food WHERE id = %s AND user_id = %s)", (food_id, user.id)),
        ("DELETE FROM food WHERE id = %s AND user_id = %s", (food_id, user.id)),
    ]):
        return err()
    return ok()

@api.route("track/foods", methods=['POST'])
@login_required
def track_foods(user):
    """Mahlzeiten für die Eat-Seite, seitenweise nach Tagen, optional gefiltert nach Flag oder Text."""
    data = json_body()
    offset = read_int(data, "offset")
    where, parameters = "f.user_id = %s", [user.id]
    if data.get("flag_id"):
        where += " AND f.id IN (SELECT food_id FROM food_flag WHERE flag_id = %s)"
        parameters.append(read_int(data, "flag_id"))
    search = str(data.get("search") or "").strip()
    if search:
        where += " AND f.food LIKE %s"
        parameters.append("%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")

    # nach Tagen blättern, damit ein Tag nicht auf zwei Seiten landet
    dates, error = sql.universel_db_query(f"SELECT DISTINCT f.date FROM food f WHERE {where} ORDER BY f.date DESC LIMIT {DAYS_PER_PAGE} OFFSET %s",
        False, (*parameters, offset * DAYS_PER_PAGE))
    if error:
        return err()
    if not dates:
        return ok({"foods": [], "more": False})
    foods, error = food_rows(where + " AND f.date BETWEEN %s AND %s", (*parameters, dates[-1]["date"], dates[0]["date"]), "f.date DESC, f.time")
    if error:
        return err()
    return ok({"foods": foods, "more": len(dates) == DAYS_PER_PAGE})

@api.route("track/food_stats", methods=['POST'])
@login_required
def track_food_stats(user):
    today = datetime.now().date()
    week = today - timedelta(days=6)
    summary, err_s = sql.universel_db_query("""
        SELECT COUNT(*) AS meals, COUNT(DISTINCT date) AS days,
            (SELECT SEC_TO_TIME(ROUND(AVG(TIME_TO_SEC(last))))
             FROM (SELECT MAX(time) AS last FROM food WHERE user_id = %s AND date >= %s GROUP BY date) AS per_day) AS avg_last
        FROM food WHERE user_id = %s AND date >= %s
    """, False, (user.id, week, user.id, week))
    top, err_t = sql.universel_db_query("""
        SELECT ff.flag_id, COUNT(*) AS count FROM food f JOIN food_flag ff ON ff.food_id = f.id
        WHERE f.user_id = %s AND f.date >= %s GROUP BY ff.flag_id ORDER BY count DESC LIMIT 4
    """, False, (user.id, today - timedelta(days=29)))
    if err_s or err_t:
        return err()
    return ok({**to_json_rows(summary)[0], "top_flags": top})

@api.route("track/food_suggestions", methods=['POST'])
@login_required
def track_food_suggestions(user):
    """Bisher gegessene Gerichte, häufigste zuerst, mit Menge und Flags vom letzten Mal."""
    rows, error = sql.universel_db_query("""
        SELECT x.food, x.count, x.size, GROUP_CONCAT(ff.flag_id) AS flag_ids FROM (
            SELECT id, food, size, COUNT(*) OVER (PARTITION BY food) AS count,
                ROW_NUMBER() OVER (PARTITION BY food ORDER BY date DESC, time DESC, id DESC) AS n
            FROM food WHERE user_id = %s
        ) AS x LEFT JOIN food_flag ff ON ff.food_id = x.id
        WHERE x.n = 1 GROUP BY x.id, x.food, x.count, x.size ORDER BY x.count DESC, x.food LIMIT 300
    """, False, (user.id,))
    if error:
        return err()
    return ok({"suggestions": split_ids(rows)})
