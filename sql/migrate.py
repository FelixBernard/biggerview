"""Einmalige Umstellungen an bestehenden Datenbanken. Jede Funktion prüft selbst, ob sie noch nötig ist."""
from sql.db import init_query, run_queries, universel_db_query
from sql.sql import get_or_create_flag

def has_column(table:str, column:str) -> bool:
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s AND column_name = %s", False, (table, column))
    return not err and rows[0]["n"] > 0

def has_table(table:str) -> bool:
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = %s", False, (table,))
    return not err and rows[0]["n"] > 0

def has_primary_key(table:str) -> bool:
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM information_schema.table_constraints WHERE table_schema = DATABASE() AND table_name = %s AND constraint_type = 'PRIMARY KEY'", False, (table,))
    return bool(err) or rows[0]["n"] > 0   # bei einem Fehler lieber nichts anfassen


def split_names(text) -> list:
    return [name.strip()[:40] for name in (text or "").split(",") if name.strip() and name.strip().lower() != "none"]


def text_to_flags(table:str, column:str, scope:str, select:str, link_query:str, link_values):
    """Verteilt kommagetrennte Texte aus table.column auf Flags. Die Spalte wird erst gelöscht,
    wenn alle Einträge übernommen sind; bei einem Fehler bleibt sie stehen und der nächste Start versucht es erneut."""
    if not has_column(table, column):
        return
    rows, err = universel_db_query(select, False)
    if err:
        print(f"Migration {table}.{column}: konnte nicht gelesen werden")
        return
    for row in rows:
        for name in split_names(row[column]):
            flag = get_or_create_flag(row["user_id"], scope, name)
            if flag is None or init_query(link_query, link_values(row, flag["id"])):
                print(f"Migration {table}.{column}: Fehler bei {row}, Spalte bleibt")
                return
    init_query(f"ALTER TABLE {table} DROP COLUMN {column}")
    print(f"Migration {table}.{column} -> Flags fertig")


def diary_primary_key():
    """Die erste Version hat diary ohne Primary Key angelegt, dadurch konnte es einen Tag mehrfach geben.
    Doppelte Tage werden zu einem zusammengeführt, verschiedene Texte bleiben mit " / " getrennt erhalten."""
    if has_primary_key("diary"):
        return
    rows, err = universel_db_query("""
        SELECT d.user_id, d.date, d.diarytext FROM diary d
        JOIN (SELECT user_id, date FROM diary GROUP BY user_id, date HAVING COUNT(*) > 1) AS twice ON twice.user_id = d.user_id AND twice.date = d.date
    """, False)
    if err:
        print("Migration diary Primary Key: konnte nicht gelesen werden")
        return
    texts = {}
    for row in rows:
        texts.setdefault((row["user_id"], row["date"]), []).append(row["diarytext"])
    for (user_id, date), values in texts.items():
        values = [text for text in dict.fromkeys(values) if text]
        if len(values) > 1:
            values = [text for text in values if text != "Heute"]   # Standardtext von "Heute hinzufügen"
        if run_queries([
            ("DELETE FROM diary WHERE user_id = %s AND date = %s", (user_id, date)),
            ("INSERT INTO diary (user_id, date, diarytext) VALUES (%s, %s, %s)", (user_id, date, " / ".join(values) or None)),
        ]):
            print(f"Migration diary Primary Key: Fehler bei {date}, Tabelle bleibt ohne Key")
            return
    err = init_query("ALTER TABLE diary ADD PRIMARY KEY (user_id, date)")
    print(f"Migration diary Primary Key: {err}" if err else f"Migration diary Primary Key fertig, {len(texts)} doppelte Tage zusammengeführt")


def migrate():
    text_to_flags("food", "tags", "food", "SELECT id, user_id, tags FROM food WHERE tags IS NOT NULL AND tags != ''",
        "INSERT IGNORE INTO food_flag (food_id, flag_id) VALUES (%s, %s)", lambda row, flag_id: (row["id"], flag_id))
    text_to_flags("diary", "flags", "day", "SELECT user_id, date, flags FROM diary WHERE flags IS NOT NULL AND flags != ''",
        "INSERT IGNORE INTO diary_flag (user_id, date, flag_id) VALUES (%s, %s, %s)", lambda row, flag_id: (row["user_id"], row["date"], flag_id))
    # sleepid und eatid wurden immer mit 1 gefüllt und nirgends gelesen
    for column in ["sleepid", "eatid"]:
        if has_column("diary", column):
            init_query(f"ALTER TABLE diary DROP COLUMN {column}")
    # erst nach dem Umwandeln der Flags, beim Zusammenführen bleibt nur der Text
    diary_primary_key()
    # skills (user_id, skilltext, score) wurde nie benutzt, an ihre Stelle treten skill und skill_log
    if has_table("skills"):
        rows, err = universel_db_query("SELECT COUNT(*) AS n FROM skills", False)
        if not err and rows[0]["n"] == 0:
            init_query("DROP TABLE skills")
