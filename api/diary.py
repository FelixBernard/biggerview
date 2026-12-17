from datetime import datetime, timedelta
import sql.sql as sql
from api import api
from api.helpers import ok, err, login_required, json_body, read_date, read_int, to_json_rows, split_ids, BadInput
from api.flags import read_flag_ids, check_flags, replace_links

@api.route("diary", methods=['POST'])
@login_required
def api_diary(user):
    offset = read_int(json_body(), 'offset')
    liste, error = sql.universel_db_query("""
        SELECT d.date, d.diarytext, GROUP_CONCAT(df.flag_id) AS flag_ids
        FROM diary d LEFT JOIN diary_flag df ON df.user_id = d.user_id AND df.date = d.date
        WHERE d.user_id = %s GROUP BY d.user_id, d.date ORDER BY d.date DESC LIMIT 50 OFFSET %s
    """, False, (user.id, offset*50))
    if error:
        return err()
    return ok({"datas": to_json_rows(split_ids(liste))})

@api.route("today", methods=['POST'])
@login_required
def api_today(user):
    if sql.insert_diary(user.id, datetime.now().date(), "Heute"):
        return err(status=400)
    return ok()

@api.route('update_diary', methods=['POST'])
@login_required
def update_diary(user):
    data = json_body()
    date = read_date(data)
    if data.get('field') != 'diarytext':
        raise BadInput("Ungültiges Feld")
    if sql.insert_query("UPDATE diary SET diarytext = %s WHERE date = %s AND user_id = %s", (data.get('value'), date, user.id)):
        return err()
    return ok()

@api.route('diary/flags', methods=['POST'])
@login_required
def diary_flags(user):
    """Ersetzt die Flags eines Tages."""
    data = json_body()
    date = read_date(data)
    flag_ids = read_flag_ids(data)
    check_flags(user.id, "day", flag_ids)
    if sql.run_queries(replace_links("diary_flag", {"user_id": user.id, "date": date}, flag_ids)):
        return err()
    return ok()

@api.route('delete_diary', methods=['POST'])
@login_required
def delete_diary(user):
    date = read_date(json_body())
    if sql.run_queries([
        ("DELETE FROM diary_flag WHERE date = %s AND user_id = %s", (date, user.id)),
        ("DELETE FROM diary WHERE date = %s AND user_id = %s", (date, user.id)),
    ]):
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
        if sql.insert_query("INSERT IGNORE INTO diary (user_id, date, diarytext) VALUES (%s, %s, 'Heute')", (user.id, day)):
            return err()
        day += timedelta(days=1)
    return ok()
