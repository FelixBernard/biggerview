from sql.db import init_query, insert_query, run_queries, universel_db_query  # noqa: F401

COLOR_COUNT = 8    # colors for flags and skills, see COLORS in static/js/lib/common.js

def insert_diary(user_id, date, diarytext) -> bool:
    return init_query("INSERT INTO diary (user_id, date, diarytext) VALUES (%s, %s, %s)", (user_id, date, diarytext))


def insert_log(time, kind, status, mas):
    return init_query("INSERT INTO log VALUES (%s, %s, %s, %s)", (time, kind, status, mas))

def insert_request_log(time, kind, status, ip, path):
    return init_query("INSERT INTO requestlog (time, kind, status, ip, path) VALUES (%s, %s, %s, %s, %s)", (time, kind, status, ip, path))


ACCOUNT_COLUMNS = "id, email, password, role, totp_secret, totp_step, created, last_login"

def get_account(id:int):
    rows, err = universel_db_query(f"SELECT {ACCOUNT_COLUMNS} FROM account WHERE id = %s", False, (id,))
    return None if err or not rows else rows[0]

def get_account_by_email(email:str):
    rows, err = universel_db_query(f"SELECT {ACCOUNT_COLUMNS} FROM account WHERE email = %s", False, (email,))
    return None if err or not rows else rows[0]


def return_show_all(rank:str, limit:int, offset:int, addition:str="") -> list:
    # rank = rank.replace('_session', '')
    # rank = rank.replace('_key', '')
    foo, err = universel_db_query(f"SELECT * FROM {rank} {addition} LIMIT {limit} OFFSET {offset} ")
    if err or len(foo) == 0:
        return [], True
    return foo, False


def get_flag(user_id:int, scope:str, name:str):
    rows, err = universel_db_query("SELECT id, name, color FROM flag WHERE user_id = %s AND scope = %s AND name = %s", False, (user_id, scope, name))
    return None if err or not rows else rows[0]

def get_or_create_flag(user_id:int, scope:str, name:str):
    """Returns the flag as a dict, creates it with the next color if it is missing. None on an error."""
    flag = get_flag(user_id, scope, name)
    if flag:
        return flag
    count, err = universel_db_query("SELECT COUNT(*) AS n FROM flag WHERE user_id = %s AND scope = %s", False, (user_id, scope))
    if err or init_query("INSERT INTO flag (user_id, scope, name, color) VALUES (%s, %s, %s, %s)", (user_id, scope, name, count[0]["n"] % COLOR_COUNT)):
        return None
    return get_flag(user_id, scope, name)
