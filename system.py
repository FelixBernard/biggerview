import getpass
import secrets
from datetime import datetime
import sql.init as init_files
from sql.migrate import has_table, migrate
import sql.sql as sql
from scripts import auth
from config import Config

def init_server(set_admin_manually:bool=True):
    init_files.create_all()
    if has_table("bvsystem"):
        config, err = sql.universel_db_query("SELECT salt FROM bvsystem", False)
        if not err and config:
            Config.SALT = config[0]["salt"]
    migrate()
    auth.clean_up()
    print("Databases checked/created")

    accounts, err = sql.universel_db_query("SELECT COUNT(*) AS n FROM account", False)
    if not err and accounts[0]["n"] == 0:
        if set_admin_manually:
            new_account("admin")
        else:
            first_admin()

def new_account(role:str):
    email = input(f'{role.capitalize()} email: ')
    password = getpass.getpass('Password: ')
    if len(password) < auth.MIN_PASSWORD or password != getpass.getpass('Again: '):
        print(f'The passwords differ or are shorter than {auth.MIN_PASSWORD} characters -- nothing created')
        return
    err = auth.create_account(email, password, role)
    print(f'Error: {err}' if err else f'{role.capitalize()} {email} created')

def first_admin():
    password = secrets.token_urlsafe(12)
    err = auth.create_account("admin@admin.com", password, "admin")
    if err:
        print(f"Admin could not be created: {err}")
        return
    print(f"Admin created: admin@admin.com with the password {password}")
    print("On the first login the app sets up the code from an authenticator app, change the password on /profile")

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
        'new admin': lambda: new_account('admin'),
        'new member': lambda: new_account('member'),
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
