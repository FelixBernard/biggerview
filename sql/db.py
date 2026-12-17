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
    """Führt eine schreibende Query aus. Gibt False oder den Fehler als Text zurück."""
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
    """Führt [(query, parameters), ...] in einer Transaktion aus. Gibt False oder den Fehler als Text zurück, bei einem Fehler wird nichts übernommen."""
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
    """Gibt (Liste von dicts, err) zurück. with_col_names setzt eine Zeile mit den Spaltennamen an den Anfang."""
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
