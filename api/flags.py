import sql.sql as sql
from api import api
from api.helpers import ok, err, login_required, json_body, read_int, BadInput

# Tabelle, die die Flags eines Bereichs mit den Einträgen verbindet
LINK_TABLES = {"day": "diary_flag", "food": "food_flag"}
MAX_NAME = 40


def read_scope(data:dict) -> str:
    if data.get("scope") not in LINK_TABLES:
        raise BadInput("Ungültiger Bereich")
    return data["scope"]

def read_name(data:dict) -> str:
    name = str(data.get("name") or "").strip()
    if not name or len(name) > MAX_NAME or "," in name:
        raise BadInput(f"Name: 1 bis {MAX_NAME} Zeichen, kein Komma")
    return name

def read_flag_ids(data:dict) -> list:
    try:
        return sorted({int(flag_id) for flag_id in data.get("flag_ids") or []})
    except (TypeError, ValueError):
        raise BadInput("flag_ids: ungültige Liste")

def check_flags(user_id:int, scope:str, flag_ids:list):
    """Alle Flags müssen dem Nutzer gehören und zum Bereich passen."""
    if not flag_ids:
        return
    rows, error = sql.universel_db_query(f"SELECT COUNT(*) AS n FROM flag WHERE user_id = %s AND scope = %s AND id IN ({', '.join(['%s'] * len(flag_ids))})",
        False, (user_id, scope, *flag_ids))
    if error:
        raise RuntimeError(error)
    if rows[0]["n"] != len(flag_ids):
        raise BadInput("Unbekanntes Flag")

def replace_links(table:str, key:dict, flag_ids:list) -> list:
    """Queries für sql.run_queries, die die Flags eines Eintrags durch flag_ids ersetzen. key: Spalten, die den Eintrag bestimmen."""
    where = " AND ".join(f"{column} = %s" for column in key)
    columns = ", ".join([*key, "flag_id"])
    placeholders = ", ".join(["%s"] * (len(key) + 1))
    return [(f"DELETE FROM {table} WHERE {where}", tuple(key.values()))] + [
        (f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", (*key.values(), flag_id)) for flag_id in flag_ids]

def own_flag(user_id:int, flag_id:int) -> dict:
    rows, error = sql.universel_db_query("SELECT id, scope, name, color FROM flag WHERE id = %s AND user_id = %s", False, (flag_id, user_id))
    if error:
        raise RuntimeError(error)
    if not rows:
        raise BadInput("Unbekanntes Flag")
    return rows[0]


@api.route("flags/list", methods=['POST'])
@login_required
def flags_list(user):
    scope = read_scope(json_body())
    rows, error = sql.universel_db_query(f"""
        SELECT f.id, f.name, f.color, (SELECT COUNT(*) FROM {LINK_TABLES[scope]} l WHERE l.flag_id = f.id) AS count
        FROM flag f WHERE f.user_id = %s AND f.scope = %s ORDER BY f.name
    """, False, (user.id, scope))
    if error:
        return err()
    return ok({"flags": rows})

@api.route("flags/create", methods=['POST'])
@login_required
def flags_create(user):
    """Gibt es den Namen schon, kommt das bestehende Flag zurück."""
    data = json_body()
    flag = sql.get_or_create_flag(user.id, read_scope(data), read_name(data))
    if flag is None:
        return err()
    return ok({"flag": flag})

@api.route("flags/update", methods=['POST'])
@login_required
def flags_update(user):
    data = json_body()
    flag = own_flag(user.id, read_int(data, "id"))
    if "name" in data:
        name = read_name(data)
        other = sql.get_flag(user.id, flag["scope"], name)
        if other and other["id"] != flag["id"]:
            raise BadInput(f"{name} gibt es schon")
        flag["name"] = name
    if "color" in data:
        color = read_int(data, "color")
        if not 0 <= color < sql.FLAG_COLOR_COUNT:
            raise BadInput("Ungültige Farbe")
        flag["color"] = color
    if sql.insert_query("UPDATE flag SET name = %s, color = %s WHERE id = %s", (flag["name"], flag["color"], flag["id"])):
        return err()
    return ok({"flag": flag})

@api.route("flags/delete", methods=['POST'])
@login_required
def flags_delete(user):
    flag = own_flag(user.id, read_int(json_body(), "id"))
    if sql.run_queries([
        (f"DELETE FROM {LINK_TABLES[flag['scope']]} WHERE flag_id = %s", (flag["id"],)),
        ("DELETE FROM flag WHERE id = %s", (flag["id"],)),
    ]):
        return err()
    return ok()
