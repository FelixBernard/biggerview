"""Einmalige Umstellungen an bestehenden Datenbanken. Jede Funktion prüft selbst, ob sie noch nötig ist."""
from sql.db import init_query, universel_db_query
from sql.sql import get_or_create_flag

def has_column(table:str, column:str) -> bool:
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s AND column_name = %s", False, (table, column))
    return not err and rows[0]["n"] > 0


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


def migrate():
    text_to_flags("food", "tags", "food", "SELECT id, user_id, tags FROM food WHERE tags IS NOT NULL AND tags != ''",
        "INSERT IGNORE INTO food_flag (food_id, flag_id) VALUES (%s, %s)", lambda row, flag_id: (row["id"], flag_id))
    text_to_flags("diary", "flags", "day", "SELECT user_id, date, flags FROM diary WHERE flags IS NOT NULL AND flags != ''",
        "INSERT IGNORE INTO diary_flag (user_id, date, flag_id) VALUES (%s, %s, %s)", lambda row, flag_id: (row["user_id"], row["date"], flag_id))
    # sleepid und eatid wurden immer mit 1 gefüllt und nirgends gelesen
    for column in ["sleepid", "eatid"]:
        if has_column("diary", column):
            init_query(f"ALTER TABLE diary DROP COLUMN {column}")
