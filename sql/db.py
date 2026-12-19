import os
import mysql.connector

def connect():
    return mysql.connector.connect(
        host=os.environ.get('DB_HOST'),
        user=os.environ.get('DB_USER'),
        passwd=os.environ.get('DB_PASSWORD'),
        database=os.environ.get('DB_NAME'),
        auth_plugin='mysql_native_password',
    )

def init_query(query, parameters=None):
    """Runs a writing query. Returns False or the error as text."""
    try:
        database = connect()
    except mysql.connector.Error as e:
        return str(e)
    cursor = database.cursor()
    try:
        cursor.execute(query, parameters)
        database.commit()
        return False
    except Exception as e:
        return str(e)
    finally:
        cursor.close()
        database.close()

def insert_query(query, parameters=None):
    return init_query(query, parameters)

def run_queries(queries:list):
    """Runs [(query, parameters), ...] in one transaction. Returns False or the error as text, after an error nothing is committed."""
    try:
        database = connect()
    except mysql.connector.Error as e:
        return str(e)
    cursor = database.cursor()
    try:
        for query, parameters in queries:
            cursor.execute(query, parameters)
        database.commit()
        return False
    except Exception as e:
        database.rollback()
        return str(e)
    finally:
        cursor.close()
        database.close()

def universel_db_query(query, with_col_names:bool=True, parameters:tuple=None):
    """Returns (list of dicts, err). with_col_names puts a row with the column names first."""
    try:
        database = connect()
    except mysql.connector.Error as e:
        print(f"Error: {e} -- no database connection")
        return [{"error": str(e)}], True
    cursor = database.cursor()
    try:
        cursor.execute(query, parameters)
        column_names = [column[0] for column in cursor.description]
        results = [dict(zip(column_names, column_names))] if with_col_names else []
        results += [dict(zip(column_names, row)) for row in cursor.fetchall()]
        return results, False
    except Exception:
        return [{"error": "error"}], True
    finally:
        cursor.close()
        database.close()
