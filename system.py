from datetime import datetime
import sql.init as init_files
from sql.migrate import migrate
import sql.sql as sql
from user.user import Admin
from scripts.func import hash_in, generate_confirmation_code
from config import Config

def init_server(set_admin_manually:bool=True):
    init_files.create_all()
    migrate()
    print("Databases checked/created")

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

    # set up the admin
    if create_admin:
        if set_admin_manually:
            new_admin()
            print("Admin created (manually)")
        else:
            new_prep_admin()
            print("Admin created (preparation)")

def new_admin():
    e_mail = input('Admin email: ')
    password = input('Admin password: ')
    admin = Admin(email=e_mail)
    admin.set_new_admin(first=True)
    sql.insert_general_user_table(admin.email, hash_in(f'{password}{Config.SALT}'))
    # sql.init_query(f"Update adminveri set active = 1 where id = %s", (admin.id,)) -- so the first admin can log in?

def new_prep_admin():
    e_mail = "admin@admin.com"
    password = "admin"
    admin = Admin(email=e_mail)
    admin.set_new_admin(first=True)
    sql.insert_general_user_table(admin.email, hash_in(f'{password}{Config.SALT}'))
    print(f"Admin created with email {e_mail} and password {password}")

def sql_query():
    while ((x := input('Init/Insert/Delete -> 1 || Select -> 2 || quit -> cancel: ')) != 'quit'):
        if x != '1' and x != '2':
            print('error')
            break
        q = input('Query: ')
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
    while input("Add a diary entry? (yes/no): ") != 'no':
        user_id = int(input("User ID: "))
        date_str = input("Date (DD-MM-YYYY): ")
        
        try:
            formatted_date = datetime.strptime(date_str, "%d-%m-%Y").date()
            
            sql.insert_diary(date=formatted_date, user_id=user_id, diarytext="Heute")
            print("Diary entry added.")
            
        except Exception as e:
            print(f"Error: {e}")

if __name__ == '__main__':
    dic = {
        'init server': init_server,
        'new admin': new_admin,
        'new prep admin': new_prep_admin,
        'query': sql_query,
        'reqestlog': lambda: print(sql.universel_db_query("SELECT DATE_FORMAT(STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f'), '%Y-%m-%d %H:00:00') AS hour, COUNT(*) AS request_count FROM requestlog WHERE STR_TO_DATE(time, '%Y-%m-%d %H:%i:%s.%f') >= DATE_SUB(NOW(), INTERVAL 7 DAY) GROUP BY hour ORDER BY hour")),
        'add diary entry': add_diary_entry
    }
    while ((i := input('Action (quit to exit): ')) != 'quit'):
        if i in dic:
            dic[i]()
        else:
            print('not in command list')
            print('--------------')
            for i in dic:
                print(i)
