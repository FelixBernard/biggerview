from sql.sql import init_query

'''
Essancal
'''

def create_system_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS bvsystem (adminkey text, salt text, adminprefix text)")

def create_general_user_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS user (email VARCHAR(254), password text, PRIMARY KEY (email))")

def create_general_rank_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS userrank (id int, rank text)")

def create_general_client_session_id_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS clientsession (id int not null Auto_increment, session_id text, ip text, time_stemp text, useragent text, PRIMARY KEY (id))")

def create_general_client_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS client (id int not null Auto_increment, ip text, time_stemp text, PRIMARY KEY (id))")

def create_general_member_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS member (id int not null Auto_increment, email text, ip text, entry_date text, first_name text, last_name text, street text, house_number text, town text, town_number text, country text, PRIMARY KEY (id))")

def create_general_member_session_id_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS membersession (id int, session_id text, ip text, time_stemp text)")

def create_general_admin_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS admin (id int not null Auto_increment, email text, ip text, entry_date text, name text, second_name text, PRIMARY KEY (id))")

def create_general_admin_session_id_table() -> bool:
    init_query("CREATE TABLE IF NOT EXISTS adminsession (id int, session_id text, time_stemp	text)")

def create_general_admin_key_table():
    init_query("CREATE TABLE IF NOT EXISTS adminveri (id int, veri text, active bool, time_stemp	text)")


def create_diary_table():
    init_query("CREATE TABLE IF NOT EXISTS diary (user_id int, date DATE, diarytext text, PRIMARY KEY (user_id, date))")

'''
Tracking
night.date ist der Tag, an dem man aufgewacht ist
'''

def create_night_table():
    init_query("CREATE TABLE IF NOT EXISTS night (user_id int, date DATE, bedtime DATETIME, waketime DATETIME, latency int, wakeups int, quality int, rested int, location varchar(100), note text, PRIMARY KEY (user_id, date))")

def create_day_table():
    init_query("CREATE TABLE IF NOT EXISTS day (user_id int, date DATE, mood int, energy int, stress int, weight float, sport_minutes int, sport_kind varchar(100), sport_end TIME, caffeine int, last_caffeine TIME, alcohol int, nap_minutes int, sick bool, note text, PRIMARY KEY (user_id, date))")

def create_food_table():
    init_query("CREATE TABLE IF NOT EXISTS food (id int not null Auto_increment, user_id int, date DATE, time TIME, food text, size int, PRIMARY KEY (id))")

'''
Flags
scope 'day' für Diary-Tage, 'food' für Mahlzeiten; color ist der Index in COLORS (static/js/lib/common.js)
'''

def create_flag_table():
    init_query("CREATE TABLE IF NOT EXISTS flag (id int not null Auto_increment, user_id int, scope varchar(10), name varchar(40), color int, PRIMARY KEY (id), UNIQUE (user_id, scope, name))")

def create_diary_flag_table():
    init_query("CREATE TABLE IF NOT EXISTS diary_flag (user_id int, date DATE, flag_id int, PRIMARY KEY (user_id, date, flag_id))")

def create_food_flag_table():
    init_query("CREATE TABLE IF NOT EXISTS food_flag (food_id int, flag_id int, PRIMARY KEY (food_id, flag_id))")

'''
Skills
skill_log: ein Eintrag pro Skill und Tag, points 1 bis 3 (etwas, normal, viel)
skill_link: skill_id zählt für parent_id mit, nur eine Ebene: ein parent zählt selbst für keinen anderen
skill_note: Notizen zu einem Skill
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

def create_blocked_ip_table():
    init_query("CREATE TABLE IF NOT EXISTS blockedip (id int not null Auto_increment, ip text, time_stemp text, PRIMARY KEY (id))")

def create_log_table():
    init_query("CREATE TABLE IF NOT EXISTS log (time text, kind text, status text, massage text)")

def create_errlog_table():
    init_query("CREATE TABLE IF NOT EXISTS errlog (time text, kind text, status text, massage text)")

def create_requestlog_table():
    init_query("CREATE TABLE IF NOT EXISTS requestlog (time text,  kind text, status text, ip text, useragent text, path text)")

def create_all():
    create_system_table()

    create_general_user_table()
    create_general_member_table()
    create_general_member_session_id_table()
    create_general_admin_table()
    create_general_admin_session_id_table()
    create_general_admin_key_table()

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

    create_blocked_ip_table()
    create_log_table()
    create_errlog_table()
    create_requestlog_table()
