from datetime import datetime
import sql.init as init_files
import sql.sql as sql
from user.user import Admin
from scripts.func import hash_in, generate_confirmation_code
from config import Config

def init_server(set_admin_manually:bool=True):
    # Alle DB's für Nutzer erzeugen
    init_files.create_system_table()
    
    init_files.create_general_user_table()
    init_files.create_general_member_table()
    init_files.create_general_member_session_id_table()
    init_files.create_general_admin_table()
    init_files.create_general_admin_session_id_table()
    init_files.create_general_admin_key_table()

    init_files.create_diary_table()
    init_files.create_eat_table()
    init_files.create_meal_table()
    init_files.create_mealocc_table()
    init_files.create_sleep_table()
    init_files.create_skills_table()
    
    # System Datenbanken
    init_files.create_blocked_ip_table()
    init_files.create_log_table()
    init_files.create_errlog_table()
    init_files.create_requestlog_table()

    print("Datenbanken gecheckt/erstellt")

    create_admin = False
    config, err = sql.universel_db_query("SELECT * FROM bvsystem", False, None)
    if len(config) != 0:
        Config.SALT = config[0]["salt"]
        Config.ADMIN_KEY = config[0]["adminkey"]
        Config.ADMIN_PREFIX = config[0]["adminprefix"]
        print("Configs loaded")
    else: 
        Config.ADMIN_KEY = generate_confirmation_code(20)
        Config.SALT = generate_confirmation_code(5)
        Config.ADMIN_PREFIX = generate_confirmation_code(9)
        sql.insert_query("INSERT INTO bvsystem (adminkey, salt, adminprefix) VALUES (%s, %s, %s)", (Config.ADMIN_KEY, Config.SALT, Config.ADMIN_PREFIX))
        create_admin = True
        print("Configs set")

    # Admin festlegen
    if create_admin:
        if set_admin_manually:
            new_admin()
            print("Admin angelegt (manually)")
        else:
            new_prep_admin()
            print("Admin angelegt (preparation)")

def new_admin():
    e_mail = input('lege eine Admin email fest: ')
    password = input('lege ein Admin password fest: ')
    admin = Admin(email=e_mail)
    admin.set_new_admin(first=True)
    sql.insert_general_user_table(admin.email, hash_in(f'{password}{Config.SALT}'))
    # sql.init_query(f"Update adminveri set active = 1 where id = %s", (admin.id,)) -- weil der erste Admin so rein darf?

def new_prep_admin():
    e_mail = "admin@admin.com"
    password = "admin"
    admin = Admin(email=e_mail)
    admin.set_new_admin(first=True)
    sql.insert_general_user_table(admin.email, hash_in(f'{password}{Config.SALT}'))
    print(f"Admin angelegt mit Email: {e_mail} und Passwort: {password}")

def sql_query():
    while ((x := input('Init/Insert/Delete -> 1 || Select -> 2 || quit -> abbruch: ')) != 'quit'):
        if x != '1' and x != '2':
            print('error')
            break
        q = input('Geben sie ihre query ein: ')
        if int(x) == 1:
            try:
                err = sql.init_query(q)
                print(f"Error: {err}")
            except Exception as e:
                print('error' + str(e))
        elif int(x) == 2:
            try:
                foo, err = sql.universel_db_query(q)
                print(foo)
                print(f"Error: {err}")
            except Exception as e:
                print('error' + str(e))
        else:
            print('error')

def add_diary_entry():
    while input("Möchten Sie einen Tagebucheintrag hinzufügen? (ja/nein): ") != 'nein':
        user_id = int(input("User ID: "))
        date_str = input("Date (TT-MM-JJJJ): ")
        
        try:
            formatted_date = datetime.strptime(date_str, "%d-%m-%Y").date()
            
            sql.insert_diary(
                date=formatted_date, 
                user_id=user_id, 
                diarytext="Heute", 
                flags="none", 
                sleepid=1, 
                eatid=1
            )
            print("Diary entry added.")
            
        except Exception as e:
            print(f"Fehler: {e}")

if __name__ == '__main__':
    dic = {
        'init server': init_server,
        'new admin': new_admin,
        'new prep admin': new_prep_admin,
        'query': sql_query,
        'reqestlog': lambda: print(sql.universel_db_query("SELECT DATE_FORMAT(STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f'), '%Y-%m-%d %H:00:00') AS hour, COUNT(*) AS request_count FROM requestlog WHERE STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f') >= DATE_SUB(NOW(), INTERVAL 7 DAY) GROUP BY hour ORDER BY hour")),
        'add diary entry': add_diary_entry
    }
    while ((i := input('aktion(quit zum beenden): ')) != 'quit'):
        if i in dic:
            dic[i]()
        else:
            print('not in command list')
            print('--------------')
            for i in dic:
                print(i)
