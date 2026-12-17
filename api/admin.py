import sql.sql as sql
from api import api
from api.helpers import ok, err, admin_required, json_body, read_int

@api.route("admin/log", methods=['POST'])
@admin_required
def api_log():
    offset = read_int(json_body(), 'offset')
    liste, error = sql.return_show_all("log", 50, offset*50, "order by time desc")
    masg = {
        "primary_key": "time",
        "datas": liste
    }
    if error:
        return err(masg, 400)
    return ok(masg)

@api.route("admin/requests", methods=['POST'])
@admin_required
def api_request():
    liste, error = sql.universel_db_query("select useragent, count(useragent) as count from requestlog group by useragent having count > 1 order by count desc", False)
    if error:
        return err({"datas": liste})
    return ok({"datas": liste})

@api.route("admin/activity", methods=['POST'])
@admin_required
def api_activity():
    liste, error = sql.universel_db_query("""
        SELECT DATE_FORMAT(STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f'), '%Y-%m-%d %H:00:00') AS hour, COUNT(*) AS request_count
        FROM requestlog
        WHERE STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f') >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        GROUP BY hour
        ORDER BY hour
    """, False)
    if error:
        return err({"datas": liste})
    return ok({"datas": liste})
