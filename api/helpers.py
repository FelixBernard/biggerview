from functools import wraps
from datetime import datetime, timedelta
from flask import request, jsonify, make_response, abort
import sql.sql as sql
from scripts.func import create_post_response
from scripts.user_setup import set_up_user


class BadInput(Exception):
    """Ungültige Eingabe vom Client, wird als 400 beantwortet."""


def ok(massage=None):
    return jsonify(create_post_response('ok', [] if massage is None else massage)), 200

def err(massage=None, status=500):
    return jsonify(create_post_response('err', [] if massage is None else massage)), status


def login_required(route):
    """Übergibt den eingeloggten Nutzer als ersten Parameter, sonst 401."""
    @wraps(route)
    def wrapper(*args, **kwargs):
        user, response = set_up_user(request, make_response(""))
        if user.rank == 'client':
            abort(401)
        return route(user, *args, **kwargs)
    return wrapper

def admin_required(route):
    @wraps(route)
    def wrapper(*args, **kwargs):
        user, response = set_up_user(request, make_response(""))
        if user.rank != 'admin':
            abort(404)
        return route(*args, **kwargs)
    return wrapper


def json_body() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}

def read_date(data:dict, key:str="date"):
    try:
        return datetime.strptime(data[key], "%Y-%m-%d").date()
    except (TypeError, KeyError, ValueError):
        raise BadInput("Ungültiges Datum")

def read_int(data:dict, key:str) -> int:
    try:
        return int(data[key])
    except (TypeError, KeyError, ValueError):
        raise BadInput(f"{key} fehlt")


def read_ids(data:dict, key:str) -> list:
    """Liste von ids ohne Doppelte, sortiert."""
    try:
        return sorted({int(item) for item in data.get(key) or []})
    except (TypeError, ValueError):
        raise BadInput(f"{key}: ungültige Liste")


def parse_fields(data:dict, fields:dict) -> dict:
    """Wandelt Formularwerte in DB-Werte um, leere Felder werden NULL.
    fields: Feldname -> "time" | "text" | "bool" | "float" | "int" | (min, max)"""
    values = {}
    for name, kind in fields.items():
        raw = data.get(name)
        try:
            values[name] = parse_value(raw, kind)
        except (TypeError, ValueError):
            raise BadInput(f"{name}: ungültiger Wert")
        if isinstance(kind, tuple) and values[name] is not None and not kind[0] <= values[name] <= kind[1]:
            raise BadInput(f"{name} muss zwischen {kind[0]} und {kind[1]} liegen")
    return values

def parse_value(raw, kind):
    if raw is None or raw == '':
        return None
    if kind == "time":
        return datetime.strptime(raw[:5], "%H:%M").time()
    if kind == "text":
        return str(raw).strip() or None
    if kind == "bool":
        return bool(raw)
    if kind == "float":
        return float(raw)
    value = int(raw)
    if kind == "int" and value < 0:
        raise ValueError
    return value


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

def split_ids(rows:list, key:str="flag_ids") -> list:
    """GROUP_CONCAT liefert die ids als Text "3,7", daraus wird [3, 7]."""
    for row in rows:
        row[key] = [int(i) for i in row[key].split(",")] if row[key] else []
    return rows


def upsert(table:str, user_id:int, date, values:dict):
    columns = ["user_id", "date"] + list(values)
    updates = ", ".join(f"{col} = VALUES({col})" for col in values)
    query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))}) ON DUPLICATE KEY UPDATE {updates}"
    return sql.insert_query(query, (user_id, date, *values.values()))
