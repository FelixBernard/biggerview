import os
import mysql.connector

def init_query(query, parameters=None):
    err = False
    try:
        database =  mysql.connector.connect(
            host=os.environ.get('DB_HOST'),
            user=os.environ.get('DB_USER'),
            passwd=os.environ.get('DB_PASSWORD'),
            database=os.environ.get('DB_NAME'),
            auth_plugin='mysql_native_password',
            autocommit=False
        )
    except mysql.connector.Error as err:
        return str(err)
    try:
        curser = database.cursor()
        curser.execute(query, parameters)
        database.commit()
    except Exception as e:
        err = str(e)
    finally:
        curser.close()
        database.close()
        return err
    

def insert_query(query, parameters=None):
    return init_query(query, parameters)

def universel_db_query(query, with_col_names:bool=True, parameters:tuple=None):
    err = False
    try:
        database = mysql.connector.connect(
            host=os.environ.get('DB_HOST'),
            user=os.environ.get('DB_USER'),
            passwd=os.environ.get('DB_PASSWORD'),
            database=os.environ.get('DB_NAME'),
            auth_plugin='mysql_native_password',
            # autocommit=False
        )
    except mysql.connector.Error as err:
        print(f"Error: {err} -- no database connection")
        return [{"error": str(err)}], True

    try:
        cursor = database.cursor()
        cursor.execute(query, parameters)
        
        # Spaltennamen abrufen
        column_names = [column[0] for column in cursor.description]
        
        results = []
        if with_col_names:
            results.append(dict(zip(column_names, column_names)))
        for row in cursor.fetchall():
            results.append(dict(zip(column_names, row)))

    except:
        results = [{"error": "error"}]
        err = True
    
    finally:
        cursor.close()
        database.close()
        return results, err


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

def insert_diary(user_id, date, diarytext, flags, sleepid, eatid) -> bool:
    return init_query("INSERT INTO diary VALUES (%s, %s, %s, %s, %s, %s)", (user_id, date, diarytext, flags, sleepid, eatid))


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
    
def delete_user_session(rank, session_id, key=None) -> None:
    insert_query(f"DELETE FROM {rank}session WHERE session_id = %s", (session_id,))
    if rank == 'admin':
        insert_query("DELETE FROM adminveri WHERE veri = %s", (key,))

def delete_user(rank, id) -> None:
    insert_query(f"DELETE FROM {rank} WHERE id = %s", (id,))

def delete_password(email) -> None:
    insert_query("DELETE FROM user WHERE email = %s", (email,))


def search_blocked_ip(ip):
    return universel_db_query("SELECT * from blockedip WHERE ip = %s", False, (ip,))
    

