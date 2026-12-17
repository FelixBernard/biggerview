from datetime import datetime, timedelta
import sql.sql as sql
from api import api
from api.helpers import ok, err, login_required, json_body, read_date, read_int, to_json_rows, BadInput

@api.route("diary", methods=['POST'])
@login_required
def api_diary(user):
    offset = read_int(json_body(), 'offset')
    liste, error = sql.universel_db_query("SELECT date, diarytext, flags FROM diary where user_id = %s order by date desc limit 50 offset %s", False, (user.id, offset*50))
    if error:
        return err()
    return ok({"datas": to_json_rows(liste)})

@api.route("today", methods=['POST'])
@login_required
def api_today(user):
    if sql.insert_diary(date=datetime.now().date(), user_id=user.id, diarytext="Heute", flags="none", sleepid=1, eatid=1):
        return err(status=400)
    return ok()

@api.route('update_diary', methods=['POST'])
@login_required
def update_diary(user):
    data = json_body()
    date = read_date(data)
    field = data.get('field')
    # Nur bestimmte Spalten dürfen geändert werden, date ist Teil des Primary Keys
    if field not in ['diarytext', 'flags']:
        raise BadInput("Ungültiges Feld")
    if sql.insert_query(f"UPDATE diary SET {field} = %s WHERE date = %s AND user_id = %s", (data.get('value'), date, user.id)):
        return err()
    return ok()

@api.route('delete_diary', methods=['POST'])
@login_required
def delete_diary(user):
    date = read_date(json_body())
    if sql.insert_query("DELETE FROM diary WHERE date = %s AND user_id = %s", (date, user.id)):
        return err()
    return ok()

@api.route('add_all', methods=['POST'])
@login_required
def add_all(user):
    """Legt alle fehlenden Tage vom letzten Eintrag bis heute an."""
    last, error = sql.universel_db_query("SELECT max(date) AS last FROM diary WHERE user_id = %s", False, (user.id,))
    if error:
        return err()

    today = datetime.now().date()
    day = last[0]['last'] + timedelta(days=1) if last[0]['last'] else today
    while day <= today:
        if sql.insert_query("INSERT IGNORE INTO diary VALUES (%s, %s, 'Heute', 'none', 1, 1)", (user.id, day)):
            return err()
        day += timedelta(days=1)
    return ok()
