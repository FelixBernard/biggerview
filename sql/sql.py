from sql.db import init_query, insert_query, run_queries, universel_db_query  # noqa: F401

COLOR_COUNT = 8    # Farben für Flags und Skills, siehe COLORS in static/js/lib/common.js

def insert_general_user_table(email, password) -> bool:
    return init_query("INSERT INTO user VALUES (%s, %s)", (email, password))

def insert_general_client_table(client_id, ip, time_stemp) -> bool:
    return init_query("INSERT INTO client VALUES (%s, %s, %s)", (client_id, ip, time_stemp))

def insert_general_client_session_id_table(client_session_id, ip, time_stemp, user_agent) -> bool:
    return init_query("INSERT INTO clientsession (session_id, ip, time_stemp, useragent) VALUES (%s, %s, %s, %s)", (client_session_id, ip, time_stemp, user_agent))

def insert_general_member_table(member) -> bool:
    return init_query("INSERT INTO member VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", (member.id, member.email, member.ip, member.entry_date, member.first_name, member.last_name, member.street, member.house_number, member.town, member.town_number, member.country))

def insert_general_member_session_id_table(member_id, member_session_id, ip, entry_date) -> bool:
    return init_query("INSERT INTO membersession VALUES (%s, %s, %s, %s)", (member_id, member_session_id, ip, entry_date))

def insert_general_admin_table(admin) -> bool:
    return init_query("INSERT INTO admin (email, ip, entry_date, name, second_name) VALUES (%s, %s, %s, %s, %s)", (admin.email, admin.ip, admin.entry_date, admin.name, admin.second_name))

def insert_general_admin_session_id_table(admin_id, admin_session_id, time_stemp) -> bool:
    return init_query("INSERT INTO adminsession VALUES (%s, %s, %s)", (admin_id, admin_session_id, time_stemp))

def insert_general_admin_key_table(admin_id, admin_key, active, time_stemp) -> bool:
    return init_query("INSERT INTO adminveri VALUES (%s, %s, %s, %s)", (admin_id, admin_key, active, time_stemp))

def insert_diary(user_id, date, diarytext) -> bool:
    return init_query("INSERT INTO diary (user_id, date, diarytext) VALUES (%s, %s, %s)", (user_id, date, diarytext))


def insert_blocked_ip(ip, time) -> None:
    return init_query("INSERT INTO blockedip (ip, time_stemp) VALUES (%s, %s)", (ip, time))

def insert_log(time, kind, status, mas):
    return init_query("INSERT INTO log VALUES (%s, %s, %s, %s)", (time, kind, status, mas))

def insert_request_log(time, kind, status, ip, path):
    return init_query("INSERT INTO requestlog (time, kind, status, ip, path) VALUES (%s, %s, %s, %s, %s)", (time, kind, status, ip, path))


def search_for_cookie(rank, cookie) -> int:
    foo, err = universel_db_query(f"SELECT id FROM {rank}session WHERE session_id = %s", False, (cookie,))
    if err or (len(foo) != 1):
        return -1
    return foo[0]["id"]

def search_for_client_cookie(cookie):
    return search_for_cookie('client', cookie)

def search_for_member_cookie(cookie):
    return search_for_cookie('member', cookie)

def search_for_admin_cookie(cookie):
    return search_for_cookie('admin', cookie)

def search_for_admin_key(key) -> int:
    foo, err = universel_db_query("SELECT id FROM adminveri WHERE veri = %s", False, (key,))
    if err or (len(foo) != 1):
        return -1
    return foo[0]["id"]
        
def search_for_existing_admin_key(key) -> int:
    foo, err = universel_db_query("SELECT veri FROM adminveri WHERE veri = %s", False, (key,))
    return foo, err

def search_for_user_email(email):
    foo, err = universel_db_query("SELECT * FROM user WHERE email = %s", False, (email,))
    if err or len(foo) != 1:
        return 'err@mail', 'errhash', True
    return foo[0]['email'], foo[0]['password'], False

def get_id(rank:str, email:str):
    foo, err = universel_db_query(f"SELECT id FROM {rank} WHERE email = %s", False, (email,))
    if err or len(foo) == 0:
        return -1, True
    return foo[0]['id'], False


def get_email(id) -> str:
    foo, err = universel_db_query("SELECT email FROM member WHERE id = %s", False, (id,))
    return foo, err
        
def get_user(rank, cookie) -> int:
    foo, err = universel_db_query(f"SELECT id FROM {rank}session WHERE session_id = %s", False, (cookie,))
    # print_in_file('sql/get_user -- searche for cookie:' + str(cookie) + 'foo => ' + foo)
    return foo, err

def get_client(id) -> list:
    foo, err = universel_db_query("SELECT * FROM clientsession WHERE id = %s", False, (id,))
    if err or len(foo) != 1:
        return -1, True
    return foo[0], False

def get_member(id) -> list:
    foo, err = universel_db_query("SELECT * FROM member WHERE id = %s", False, (id,))
    if err or len(foo) != 1:
        return -1, True
    return foo[0], False


def get_admin_key(id) -> int:
    foo, err = universel_db_query("SELECT veri FROM adminveri WHERE id = %s", False, (id,))
    if err or len(foo) == 0:
        return -1
    else:
        return foo[0]['veri']
    
def get_admin_key_and_status(id) -> dict:
    foo, err = universel_db_query("SELECT veri, active FROM adminveri WHERE id = %s", False, (id,))
    if err or len(foo) == 0:
        return -1, True
    return foo, False


def return_show_all(rank:str, limit:int, offset:int, addition:str="") -> list:
    # rank = rank.replace('_session', '')
    # rank = rank.replace('_key', '')
    foo, err = universel_db_query(f"SELECT * FROM {rank} {addition} LIMIT {limit} OFFSET {offset} ")
    if err or len(foo) == 0:
        return [], True
    return foo, False
    
# der Admin-Schlüssel in adminveri bleibt: er wird nur beim Anlegen des Admins erzeugt, ohne ihn klappt kein Login mehr
def delete_user_session(rank, session_id) -> None:
    insert_query(f"DELETE FROM {rank}session WHERE session_id = %s", (session_id,))

def delete_user(rank, id) -> None:
    insert_query(f"DELETE FROM {rank} WHERE id = %s", (id,))

def delete_password(email) -> None:
    insert_query("DELETE FROM user WHERE email = %s", (email,))


def search_blocked_ip(ip):
    return universel_db_query("SELECT * from blockedip WHERE ip = %s", False, (ip,))


def get_flag(user_id:int, scope:str, name:str):
    rows, err = universel_db_query("SELECT id, name, color FROM flag WHERE user_id = %s AND scope = %s AND name = %s", False, (user_id, scope, name))
    return None if err or not rows else rows[0]

def get_or_create_flag(user_id:int, scope:str, name:str):
    """Gibt das Flag als dict zurück, legt es mit der nächsten Farbe an, falls es fehlt. None bei Fehler."""
    flag = get_flag(user_id, scope, name)
    if flag:
        return flag
    count, err = universel_db_query("SELECT COUNT(*) AS n FROM flag WHERE user_id = %s AND scope = %s", False, (user_id, scope))
    if err or init_query("INSERT INTO flag (user_id, scope, name, color) VALUES (%s, %s, %s, %s)", (user_id, scope, name, count[0]["n"] % COLOR_COUNT)):
        return None
    return get_flag(user_id, scope, name)
