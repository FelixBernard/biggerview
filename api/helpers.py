from functools import wraps
from datetime import datetime, timedelta
from flask import request, jsonify, abort
import sql.sql as sql
from scripts.auth import current_user
from scripts.func import create_post_response


class BadInput(Exception):
    """Invalid input from the client, answered with 400."""


def ok(massage=None):
    return jsonify(create_post_response('ok', [] if massage is None else massage)), 200

def err(massage=None, status=500):
    return jsonify(create_post_response('err', [] if massage is None else massage)), status


def login_required(route):
    """Passes the logged-in user as the first argument, otherwise 401."""
    @wraps(route)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None:
            abort(401)
        return route(user, *args, **kwargs)
    return wrapper

def admin_required(route):
    """Like login_required, but 404 for everyone except admins."""
    @wraps(route)
    def wrapper(*args, **kwargs):
        user = current_user()
        if user is None or user.role != 'admin':
            abort(404)
        return route(user, *args, **kwargs)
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
    """List of ids without duplicates, in the order they were sent."""
    try:
        return list(dict.fromkeys(int(item) for item in data.get(key) or []))
    except (TypeError, ValueError):
        raise BadInput(f"{key}: ungültige Liste")


def parse_fields(data:dict, fields:dict) -> dict:
    """Turns form values into DB values, empty fields become NULL.
    fields: field name -> "time" | "text" | "bool" | "float" | "int" | (min, max)"""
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
    if isinstance(value, timedelta):  # mysql returns TIME as timedelta
        minutes = int(value.total_seconds()) // 60
        return f"{minutes // 60:02d}:{minutes % 60:02d}"
    if isinstance(value, datetime):
        return value.strftime("%H:%M")
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value

def to_utc(value):
    """DATETIME columns in UTC, for format_datetime in static/js/lib/common.js"""
    return value.strftime("%Y-%m-%dT%H:%M:%SZ") if value else None

def to_json_rows(rows:list) -> list:
    return [{key: to_json_value(value) for key, value in row.items()} for row in rows]

def split_ids(rows:list, key:str="flag_ids") -> list:
    """GROUP_CONCAT returns the ids as text "3,7", this makes [3, 7] of it."""
    for row in rows:
        row[key] = [int(i) for i in row[key].split(",")] if row[key] else []
    return rows


def upsert(table:str, user_id:int, date, values:dict):
    columns = ["user_id", "date"] + list(values)
    updates = ", ".join(f"{col} = VALUES({col})" for col in values)
    query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))}) ON DUPLICATE KEY UPDATE {updates}"
    return sql.insert_query(query, (user_id, date, *values.values()))
