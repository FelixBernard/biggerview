from datetime import datetime, timedelta
import sql.sql as sql
from api import api
from api.helpers import ok, err, login_required, json_body, read_date, read_int, read_ids, parse_fields, to_json_rows, split_ids, BadInput

MAX_NAME = 60
MAX_NOTE = 5000
LOG_FIELDS = {
    "points": (1, 3),   # "etwas", "normal", "viel" on the page
    "note": "text",
}
HEATMAP_DAYS = 371      # 53 weeks

# every entry counts for its own skill (owner) and for all skills that skill counts for
CONTRIB = """
    WITH contrib AS (
        SELECT skill_id AS owner, date, points FROM skill_log
        UNION ALL
        SELECT k.parent_id, l.date, l.points FROM skill_log l JOIN skill_link k ON k.skill_id = l.skill_id
    )
"""
PARENT_IDS = "(SELECT GROUP_CONCAT(parent_id) FROM skill_link WHERE skill_id = s.id) AS parent_ids"


def read_name(data:dict) -> str:
    name = str(data.get("name") or "").strip()
    if not name or len(name) > MAX_NAME:
        raise BadInput(f"Name: 1 bis {MAX_NAME} Zeichen")
    return name

def read_text(data:dict) -> str:
    text = str(data.get("text") or "").strip()
    if not text or len(text) > MAX_NOTE:
        raise BadInput(f"Notiz: 1 bis {MAX_NOTE} Zeichen")
    return text

def query(text:str, parameters:tuple) -> list:
    rows, error = sql.universel_db_query(text, False, parameters)
    if error:
        raise RuntimeError(rows[0].get("error") if rows else error)
    return rows

def own_skill(user_id:int, skill_id:int) -> dict:
    rows = query("SELECT id, name, color, archived FROM skill WHERE id = %s AND user_id = %s", (skill_id, user_id))
    if not rows:
        raise BadInput("Unbekannter Skill")
    return rows[0]

def own_note(user_id:int, note_id:int) -> dict:
    rows = query("SELECT n.id FROM skill_note n JOIN skill s ON s.id = n.skill_id WHERE n.id = %s AND s.user_id = %s", (note_id, user_id))
    if not rows:
        raise BadInput("Unbekannte Notiz")
    return rows[0]

def name_taken(user_id:int, name:str, skill_id:int=None) -> bool:
    rows = query("SELECT id FROM skill WHERE user_id = %s AND name = %s", (user_id, name))
    return any(row["id"] != skill_id for row in rows)

def check_parents(user_id:int, skill:dict, parent_ids:list):
    """Only one level: a skill that counts for others has no sub-skills, and its targets count for no other skill."""
    if not parent_ids:
        return
    if skill["id"] in parent_ids:
        raise BadInput("Ein Skill kann nicht für sich selbst zählen")
    placeholders = ", ".join(["%s"] * len(parent_ids))
    parents = query(f"SELECT id, name, (SELECT COUNT(*) FROM skill_link WHERE skill_id = s.id) AS links FROM skill s WHERE user_id = %s AND id IN ({placeholders})",
        (user_id, *parent_ids))
    if len(parents) != len(parent_ids):
        raise BadInput("Unbekannter Skill")
    if query("SELECT 1 FROM skill_link WHERE parent_id = %s LIMIT 1", (skill["id"],)):
        raise BadInput(f"Für {skill['name']} zählen schon andere Skills, deshalb kann es selbst für keinen zählen")
    for parent in parents:
        if parent["links"]:
            raise BadInput(f"{parent['name']} zählt selbst für einen anderen Skill")


@api.route("skills/list", methods=['POST'])
@login_required
def skills_list(user):
    """All skills with their sums (including the skills that count for them) and the entries of the last 53 weeks for the heatmaps."""
    today = datetime.now().date()
    skills = query(CONTRIB + f"""
        SELECT s.id, s.name, s.color, s.archived, {PARENT_IDS}, COALESCE(SUM(c.points), 0) AS xp, COUNT(DISTINCT c.date) AS days,
            COUNT(DISTINCT CASE WHEN c.date >= %s THEN c.date END) AS days_30, MAX(c.date) AS last
        FROM skill s LEFT JOIN contrib c ON c.owner = s.id
        WHERE s.user_id = %s GROUP BY s.id, s.name, s.color, s.archived ORDER BY s.archived, s.name
    """, (today - timedelta(days=29), user.id))
    logs = query("""
        SELECT l.skill_id, l.date, l.points, l.note FROM skill_log l JOIN skill s ON s.id = l.skill_id
        WHERE s.user_id = %s AND l.date > %s
    """, (user.id, today - timedelta(days=HEATMAP_DAYS)))
    for skill in skills:
        # SUM returns Decimal, which would be sent as text
        skill.update(xp=int(skill["xp"]), archived=bool(skill["archived"]))
    return ok({"skills": to_json_rows(split_ids(skills, "parent_ids")), "logs": to_json_rows(logs)})

@api.route("skills/detail", methods=['POST'])
@login_required
def skills_detail(user):
    """All entries of a skill and of the skills that count for it, and its notes."""
    skill = own_skill(user.id, read_int(json_body(), "id"))
    logs = query("""
        SELECT skill_id, date, points, note FROM skill_log
        WHERE skill_id = %s OR skill_id IN (SELECT skill_id FROM skill_link WHERE parent_id = %s) ORDER BY date DESC, skill_id
    """, (skill["id"], skill["id"]))
    notes = query("SELECT id, date, text FROM skill_note WHERE skill_id = %s ORDER BY date DESC, id DESC", (skill["id"],))
    return ok({"logs": to_json_rows(logs), "notes": to_json_rows(notes)})

@api.route("skills/day", methods=['POST'])
@login_required
def skills_day(user):
    """Active skills with their entry for a date, archived ones only if they have one on that day."""
    date = read_date(json_body())
    rows = query(CONTRIB + f"""
        SELECT s.id, s.name, s.color, d.points, d.note, {PARENT_IDS},
            (SELECT COALESCE(SUM(points), 0) FROM contrib WHERE owner = s.id) AS xp
        FROM skill s LEFT JOIN skill_log d ON d.skill_id = s.id AND d.date = %s
        WHERE s.user_id = %s AND (NOT s.archived OR d.points IS NOT NULL) ORDER BY s.position IS NULL, s.position, s.name
    """, (date, user.id))
    for row in rows:
        row["xp"] = int(row["xp"])
    return ok({"skills": split_ids(rows, "parent_ids")})

@api.route("skills/order", methods=['POST'])
@login_required
def skills_order(user):
    """Saves the order of the skills in the day list. ids: from top to bottom"""
    if sql.run_queries([("UPDATE skill SET position = %s WHERE id = %s AND user_id = %s", (position, skill_id, user.id))
            for position, skill_id in enumerate(read_ids(json_body(), "ids"))]):
        return err()
    return ok()

@api.route("skills/log", methods=['POST'])
@login_required
def skills_log(user):
    """Sets the entry of a skill for a day, without points it is deleted."""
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
    used = [row["color"] for row in query("SELECT color FROM skill WHERE user_id = %s", (user.id,))]
    color = min(range(sql.COLOR_COUNT), key=used.count)    # the first of the least used colors
    if sql.insert_query("INSERT INTO skill (user_id, name, color) VALUES (%s, %s, %s)", (user.id, name, color)):
        return err()
    return ok()

@api.route("skills/update", methods=['POST'])
@login_required
def skills_update(user):
    """Changes name, color, archived and parent_ids (the skills it counts for), each only if sent."""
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
    queries = [("UPDATE skill SET name = %s, color = %s, archived = %s WHERE id = %s", (skill["name"], skill["color"], skill["archived"], skill["id"]))]
    if "parent_ids" in data:
        parent_ids = read_ids(data, "parent_ids")
        check_parents(user.id, skill, parent_ids)
        queries.append(("DELETE FROM skill_link WHERE skill_id = %s", (skill["id"],)))
        queries += [("INSERT INTO skill_link (skill_id, parent_id) VALUES (%s, %s)", (skill["id"], parent_id)) for parent_id in parent_ids]
    if sql.run_queries(queries):
        return err()
    return ok()

@api.route("skills/delete", methods=['POST'])
@login_required
def skills_delete(user):
    skill = own_skill(user.id, read_int(json_body(), "id"))
    if sql.run_queries([
        ("DELETE FROM skill_log WHERE skill_id = %s", (skill["id"],)),
        ("DELETE FROM skill_note WHERE skill_id = %s", (skill["id"],)),
        ("DELETE FROM skill_link WHERE skill_id = %s OR parent_id = %s", (skill["id"], skill["id"])),
        ("DELETE FROM skill WHERE id = %s", (skill["id"],)),
    ]):
        return err()
    return ok()

@api.route("skills/note_add", methods=['POST'])
@login_required
def skills_note_add(user):
    data = json_body()
    skill = own_skill(user.id, read_int(data, "skill_id"))
    if sql.insert_query("INSERT INTO skill_note (skill_id, date, text) VALUES (%s, %s, %s)", (skill["id"], read_date(data), read_text(data))):
        return err()
    return ok()

@api.route("skills/note_update", methods=['POST'])
@login_required
def skills_note_update(user):
    data = json_body()
    note = own_note(user.id, read_int(data, "id"))
    if sql.insert_query("UPDATE skill_note SET text = %s WHERE id = %s", (read_text(data), note["id"])):
        return err()
    return ok()

@api.route("skills/note_delete", methods=['POST'])
@login_required
def skills_note_delete(user):
    note = own_note(user.id, read_int(json_body(), "id"))
    if sql.insert_query("DELETE FROM skill_note WHERE id = %s", (note["id"],)):
        return err()
    return ok()
