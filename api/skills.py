from datetime import datetime, timedelta
import sql.sql as sql
from api import api
from api.helpers import ok, err, login_required, json_body, read_date, read_int, parse_fields, to_json_rows, BadInput

MAX_NAME = 60
LOG_FIELDS = {
    "points": (1, 3),   # etwas, normal, viel
    "note": "text",
}
HEATMAP_DAYS = 371      # 53 Wochen


def read_name(data:dict) -> str:
    name = str(data.get("name") or "").strip()
    if not name or len(name) > MAX_NAME:
        raise BadInput(f"Name: 1 bis {MAX_NAME} Zeichen")
    return name

def own_skill(user_id:int, skill_id:int) -> dict:
    rows, error = sql.universel_db_query("SELECT id, name, color, archived FROM skill WHERE id = %s AND user_id = %s", False, (skill_id, user_id))
    if error:
        raise RuntimeError(error)
    if not rows:
        raise BadInput("Unbekannter Skill")
    return rows[0]

def name_taken(user_id:int, name:str, skill_id:int=None) -> bool:
    rows, error = sql.universel_db_query("SELECT id FROM skill WHERE user_id = %s AND name = %s", False, (user_id, name))
    if error:
        raise RuntimeError(error)
    return any(row["id"] != skill_id for row in rows)


@api.route("skills/list", methods=['POST'])
@login_required
def skills_list(user):
    """Alle Skills mit ihren Summen und die Einträge der letzten 53 Wochen für die Heatmaps."""
    today = datetime.now().date()
    skills, err_s = sql.universel_db_query("""
        SELECT s.id, s.name, s.color, s.archived, COALESCE(SUM(l.points), 0) AS xp, COUNT(l.date) AS days,
            COALESCE(SUM(l.date >= %s), 0) AS days_30, MAX(l.date) AS last
        FROM skill s LEFT JOIN skill_log l ON l.skill_id = s.id
        WHERE s.user_id = %s GROUP BY s.id ORDER BY s.archived, s.name
    """, False, (today - timedelta(days=29), user.id))
    logs, err_l = sql.universel_db_query("""
        SELECT l.skill_id, l.date, l.points, l.note FROM skill_log l JOIN skill s ON s.id = l.skill_id
        WHERE s.user_id = %s AND l.date > %s
    """, False, (user.id, today - timedelta(days=HEATMAP_DAYS)))
    if err_s or err_l:
        return err()
    for skill in skills:
        # SUM liefert Decimal, das würde als Text verschickt
        skill.update(xp=int(skill["xp"]), days_30=int(skill["days_30"]), archived=bool(skill["archived"]))
    return ok({"skills": to_json_rows(skills), "logs": to_json_rows(logs)})

@api.route("skills/day", methods=['POST'])
@login_required
def skills_day(user):
    """Aktive Skills mit ihrem Eintrag für ein Datum, archivierte nur, wenn sie an dem Tag einen haben."""
    date = read_date(json_body())
    rows, error = sql.universel_db_query("""
        SELECT s.id, s.name, s.color, d.points, d.note,
            (SELECT COALESCE(SUM(points), 0) FROM skill_log WHERE skill_id = s.id) AS xp
        FROM skill s LEFT JOIN skill_log d ON d.skill_id = s.id AND d.date = %s
        WHERE s.user_id = %s AND (NOT s.archived OR d.points IS NOT NULL) ORDER BY s.name
    """, False, (date, user.id))
    if error:
        return err()
    for row in rows:
        row["xp"] = int(row["xp"])
    return ok({"skills": rows})

@api.route("skills/log", methods=['POST'])
@login_required
def skills_log(user):
    """Setzt den Eintrag eines Skills für einen Tag, ohne points wird er gelöscht."""
    data = json_body()
    skill = own_skill(user.id, read_int(data, "skill_id"))
    date = read_date(data)
    values = parse_fields(data, LOG_FIELDS)
    if values["points"] is None:
        error = sql.insert_query("DELETE FROM skill_log WHERE skill_id = %s AND date = %s", (skill["id"], date))
    else:
        error = sql.insert_query("INSERT INTO skill_log (skill_id, date, points, note) VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE points = VALUES(points), note = VALUES(note)",
            (skill["id"], date, values["points"], values["note"]))
    if error:
        return err()
    return ok()

@api.route("skills/create", methods=['POST'])
@login_required
def skills_create(user):
    name = read_name(json_body())
    if name_taken(user.id, name):
        raise BadInput(f"{name} gibt es schon")
    rows, error = sql.universel_db_query("SELECT color FROM skill WHERE user_id = %s", False, (user.id,))
    if error:
        return err()
    used = [row["color"] for row in rows]
    color = min(range(sql.COLOR_COUNT), key=used.count)    # die erste Farbe, die am seltensten vergeben ist
    if sql.insert_query("INSERT INTO skill (user_id, name, color) VALUES (%s, %s, %s)", (user.id, name, color)):
        return err()
    return ok()

@api.route("skills/update", methods=['POST'])
@login_required
def skills_update(user):
    data = json_body()
    skill = own_skill(user.id, read_int(data, "id"))
    if "name" in data:
        skill["name"] = read_name(data)
        if name_taken(user.id, skill["name"], skill["id"]):
            raise BadInput(f"{skill['name']} gibt es schon")
    if "color" in data:
        skill["color"] = read_int(data, "color")
        if not 0 <= skill["color"] < sql.COLOR_COUNT:
            raise BadInput("Ungültige Farbe")
    if "archived" in data:
        skill["archived"] = bool(data["archived"])
    if sql.insert_query("UPDATE skill SET name = %s, color = %s, archived = %s WHERE id = %s", (skill["name"], skill["color"], skill["archived"], skill["id"])):
        return err()
    return ok()

@api.route("skills/delete", methods=['POST'])
@login_required
def skills_delete(user):
    skill = own_skill(user.id, read_int(json_body(), "id"))
    if sql.run_queries([
        ("DELETE FROM skill_log WHERE skill_id = %s", (skill["id"],)),
        ("DELETE FROM skill WHERE id = %s", (skill["id"],)),
    ]):
        return err()
    return ok()
