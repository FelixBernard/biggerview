import os
import sys
import getpass
import mysql
import mysql.connector
import sql.sql as sql
from scripts import auth

def token_files():
    print("not implemented")
    # sql_token = input('Password of the sql root: ')
    # google_token = input('Google mail token: ')
    # with open('sql/sql_token.py', 'a') as datei:
    #     datei.writelines(f"SQL_TOKEN = '{sql_token}'")
    # with open('scripts/token_google.py', 'a') as datei:
    #     datei.writelines(f"TOKEN = '{google_token}'")

def create_database():
    try:
        database = mysql.connector.connect(
            host=os.environ.get('DB_HOST'),
            user=os.environ.get('DB_USER'),
            passwd=os.environ.get('DB_PASSWORD'),
            auth_plugin='mysql_native_password'
        )
        try:
            curser = database.cursor()
            curser.execute('CREATE DATABASE biggerview')
        finally:
            curser.close()
            database.close()
    except mysql.connector.Error as err:
        print(f"Error: {err} -- no database created")

def delete_database():
    try:
        database = mysql.connector.connect(
            host=os.environ.get('DB_HOST'),
            user=os.environ.get('DB_USER'),
            passwd=os.environ.get('DB_PASSWORD'),
            auth_plugin='mysql_native_password'
        )
        try:
            curser = database.cursor()
            curser.execute('DROP DATABASE biggerview')
        finally:
            curser.close()
            database.close()
    except mysql.connector.Error as err:
        print(f"Error: {err} -- no database created")

def rebuilt_database():
    delete_database()
    create_database()

def find_account(email:str):
    account = sql.get_account_by_email(email.strip().lower())
    if account is None:
        print(f'{email} does not exist -- nothing changed')
    return account

def set_password():
    account = find_account(input('Email: '))
    if account is None:
        return
    password = getpass.getpass('New password: ')
    if len(password) < auth.MIN_PASSWORD or password != getpass.getpass('Again: '):
        print(f'The passwords differ or are shorter than {auth.MIN_PASSWORD} characters -- nothing changed')
        return
    if sql.insert_query("UPDATE account SET password = %s WHERE id = %s", (auth.hash_password(password), account["id"])):
        print('Saving failed -- nothing changed')
        return
    auth.delete_sessions(account["id"])
    print(f'Password of {account["email"]} changed, all its sessions are logged out')

def reset_2fa():
    """For a lost phone: on the next login the admin sets up the authenticator app again."""
    account = find_account(input('Email: '))
    if account is None:
        return
    if sql.insert_query("UPDATE account SET totp_secret = NULL, totp_step = NULL WHERE id = %s", (account["id"],)):
        print('Saving failed -- nothing changed')
        return
    auth.delete_sessions(account["id"])
    print(f'Authenticator app of {account["email"]} reset, all its sessions are logged out')

if __name__ == '__main__':
    dic = {
        'add_token_files': token_files,
        'create_db': create_database,
        'delete_db': delete_database,
        'rebuilt_db': rebuilt_database,
        'set_password': set_password,
        'reset_2fa': reset_2fa
    }
    # setup_server.py


    if len(sys.argv) > 1:
        sys_input = sys.argv[1]
        if sys_input in dic:
            dic[sys_input]()
        else:
            print('not in command list')
            print('--------------')
            for i in dic:
                print(i)
    else:
        while ((i := input('Action (quit to exit): ')) != 'quit'):
            if i in dic:
                dic[i]()
            else:
                print('not in command list')
                print('--------------')
                for i in dic:
                    print(i)