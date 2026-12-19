from sql.db import init_query, insert_query, run_queries, universel_db_query  # noqa: F401

COLOR_COUNT = 8    # colors for flags and skills, see COLORS in static/js/lib/common.js

def insert_diary(user_id, date, diarytext) -> bool:
    return init_query("INSERT INTO diary (user_id, date, diarytext) VALUES (%s, %s, %s)", (user_id, date, diarytext))


ACCOUNT_COLUMNS = "id, email, password, role, totp_secret, totp_step, created, last_login"

def get_account(id:int):
    rows, err = universel_db_query(f"SELECT {ACCOUNT_COLUMNS} FROM account WHERE id = %s", False, (id,))
    return None if err or not rows else rows[0]

def get_account_by_email(email:str):
    rows, err = universel_db_query(f"SELECT {ACCOUNT_COLUMNS} FROM account WHERE email = %s", False, (email,))
    return None if err or not rows else rows[0]


def delete_account(id:int):
    """The account with all its entries, in one transaction. Returns False or the error as text."""
    return run_queries([
        ("DELETE FROM food_flag WHERE food_id IN (SELECT id FROM food WHERE user_id = %s)", (id,)),
        ("DELETE FROM food WHERE user_id = %s", (id,)),
        ("DELETE FROM diary_flag WHERE user_id = %s", (id,)),
        ("DELETE FROM diary WHERE user_id = %s", (id,)),
        ("DELETE FROM flag WHERE user_id = %s", (id,)),
        ("DELETE FROM night WHERE user_id = %s", (id,)),
        ("DELETE FROM day WHERE user_id = %s", (id,)),
        ("DELETE FROM skill_log WHERE skill_id IN (SELECT id FROM skill WHERE user_id = %s)", (id,)),
        ("DELETE FROM skill_note WHERE skill_id IN (SELECT id FROM skill WHERE user_id = %s)", (id,)),
        ("DELETE FROM skill_link WHERE skill_id IN (SELECT id FROM skill WHERE user_id = %s)", (id,)),
        ("DELETE FROM skill WHERE user_id = %s", (id,)),
        ("DELETE FROM account_session WHERE account_id = %s", (id,)),
        ("DELETE FROM account WHERE id = %s", (id,)),
    ])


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
