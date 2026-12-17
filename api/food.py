import sql.sql as sql
from api import api
from api.helpers import ok, err, login_required, json_body, read_date, parse_fields, BadInput

FOOD_FIELDS = {
    "time": "time",
    "food": "text",
    "size": (1, 3),
    "tags": "text",
}

@api.route("track/food", methods=['POST'])
@login_required
def track_food(user):
    data = json_body()
    date = read_date(data)
    values = parse_fields(data, FOOD_FIELDS)
    if values["time"] is None or values["food"] is None:
        raise BadInput('Uhrzeit und Essen fehlen')
    if sql.insert_query("INSERT INTO food (user_id, date, time, food, size, tags) VALUES (%s, %s, %s, %s, %s, %s)",
            (user.id, date, values["time"], values["food"], values["size"], values["tags"])):
        return err()
    return ok()

@api.route("track/food_delete", methods=['POST'])
@login_required
def track_food_delete(user):
    if sql.insert_query("DELETE FROM food WHERE id = %s AND user_id = %s", (json_body().get('id'), user.id)):
        return err()
    return ok()
