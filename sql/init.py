from sql.sql import init_query

'''
Accounts
account.id is the user_id of all entries, role is 'member' or 'admin'. Admins also log in with a code from an
authenticator app: totp_secret is its key, totp_step the time step of the last code used, NULL until it is set up.
account_session stores sha256 of the cookie token. pending: the password was right, the code is still missing.
auth_log has the logins and failed attempts, too many failed ones block further tries for a while (scripts/auth.py).
'''

def create_account_table():
    init_query("CREATE TABLE IF NOT EXISTS account (id int not null Auto_increment, email varchar(254) not null, password text not null, role varchar(10) not null default 'member', totp_secret varchar(64), totp_step bigint, created DATETIME, last_login DATETIME, PRIMARY KEY (id), UNIQUE (email))")

def create_account_session_table():
    init_query("CREATE TABLE IF NOT EXISTS account_session (id int not null Auto_increment, token_hash char(64) not null, account_id int not null, pending bool not null default false, created DATETIME, last_seen DATETIME, expires DATETIME, ip varchar(45), user_agent varchar(255), PRIMARY KEY (id), UNIQUE (token_hash), INDEX (account_id))")

def create_auth_log_table():
    init_query("CREATE TABLE IF NOT EXISTS auth_log (id int not null Auto_increment, time DATETIME, event varchar(20), account_id int, email varchar(254), ip varchar(45), user_agent varchar(255), PRIMARY KEY (id), INDEX (time))")

'''
Diary
'''

def create_diary_table():
    init_query("CREATE TABLE IF NOT EXISTS diary (user_id int, date DATE, diarytext text, PRIMARY KEY (user_id, date))")

'''
Tracking
night.date is the day of waking up
'''

def create_night_table():
    init_query("CREATE TABLE IF NOT EXISTS night (user_id int, date DATE, bedtime DATETIME, waketime DATETIME, latency int, wakeups int, quality int, rested int, location varchar(100), note text, PRIMARY KEY (user_id, date))")

def create_day_table():
    init_query("CREATE TABLE IF NOT EXISTS day (user_id int, date DATE, mood int, energy int, stress int, weight float, sport_minutes int, sport_kind varchar(100), sport_end TIME, caffeine int, last_caffeine TIME, alcohol int, nap_minutes int, sick bool, note text, PRIMARY KEY (user_id, date))")

def create_food_table():
    init_query("CREATE TABLE IF NOT EXISTS food (id int not null Auto_increment, user_id int, date DATE, time TIME, food text, size int, PRIMARY KEY (id))")

'''
Flags
scope 'day' for diary days, 'food' for meals; color is the index in COLORS (static/js/lib/common.js)
'''

def create_flag_table():
    init_query("CREATE TABLE IF NOT EXISTS flag (id int not null Auto_increment, user_id int, scope varchar(10), name varchar(40), color int, PRIMARY KEY (id), UNIQUE (user_id, scope, name))")

def create_diary_flag_table():
    init_query("CREATE TABLE IF NOT EXISTS diary_flag (user_id int, date DATE, flag_id int, PRIMARY KEY (user_id, date, flag_id))")

def create_food_flag_table():
    init_query("CREATE TABLE IF NOT EXISTS food_flag (food_id int, flag_id int, PRIMARY KEY (food_id, flag_id))")

'''
Skills
skill_log: one entry per skill and day, points 1 to 3 ("etwas", "normal", "viel")
skill_link: skill_id counts for parent_id, only one level: a parent counts for no other skill
skill_note: notes on a skill
'''

def create_skill_table():
    init_query("CREATE TABLE IF NOT EXISTS skill (id int not null Auto_increment, user_id int, name varchar(60), color int, archived bool NOT NULL DEFAULT false, PRIMARY KEY (id), UNIQUE (user_id, name))")

def create_skill_log_table():
    init_query("CREATE TABLE IF NOT EXISTS skill_log (skill_id int, date DATE, points int, note text, PRIMARY KEY (skill_id, date))")

def create_skill_link_table():
    init_query("CREATE TABLE IF NOT EXISTS skill_link (skill_id int, parent_id int, PRIMARY KEY (skill_id, parent_id))")

def create_skill_note_table():
    init_query("CREATE TABLE IF NOT EXISTS skill_note (id int not null Auto_increment, skill_id int, date DATE, text text, PRIMARY KEY (id))")

'''
System
'''

def create_log_table():
    init_query("CREATE TABLE IF NOT EXISTS log (time text, kind text, status text, massage text)")

def create_errlog_table():
    init_query("CREATE TABLE IF NOT EXISTS errlog (time text, kind text, status text, massage text)")

def create_requestlog_table():
    init_query("CREATE TABLE IF NOT EXISTS requestlog (time text,  kind text, status text, ip text, useragent text, path text)")

def create_all():
    create_account_table()
    create_account_session_table()
    create_auth_log_table()

    create_diary_table()
    create_night_table()
    create_day_table()
    create_food_table()
    create_flag_table()
    create_diary_flag_table()
    create_food_flag_table()
    create_skill_table()
    create_skill_log_table()
    create_skill_link_table()
    create_skill_note_table()

    create_log_table()
    create_errlog_table()
    create_requestlog_table()
