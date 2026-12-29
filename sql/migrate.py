"""One-off changes to existing databases. Every function checks by itself whether it is still needed."""
import hashlib
import secrets
from sql.db import init_query, run_queries, universel_db_query
from sql.sql import get_or_create_flag
from scripts import auth

def has_column(table:str, column:str) -> bool:
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM information_schema.columns WHERE table_schema = DATABASE() AND table_name = %s AND column_name = %s", False, (table, column))
    return not err and rows[0]["n"] > 0

def has_table(table:str) -> bool:
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = %s", False, (table,))
    return not err and rows[0]["n"] > 0

def has_primary_key(table:str) -> bool:
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM information_schema.table_constraints WHERE table_schema = DATABASE() AND table_name = %s AND constraint_type = 'PRIMARY KEY'", False, (table,))
    return bool(err) or rows[0]["n"] > 0   # on an error rather touch nothing


def split_names(text) -> list:
    return [name.strip()[:40] for name in (text or "").split(",") if name.strip() and name.strip().lower() != "none"]


def text_to_flags(table:str, column:str, scope:str, select:str, link_query:str, link_values):
    """Turns the comma separated texts in table.column into flags. The column is only dropped once
    all entries are moved; after an error it stays and the next start tries again."""
    if not has_column(table, column):
        return
    rows, err = universel_db_query(select, False)
    if err:
        print(f"Migration {table}.{column}: could not be read")
        return
    for row in rows:
        for name in split_names(row[column]):
            flag = get_or_create_flag(row["user_id"], scope, name)
            if flag is None or init_query(link_query, link_values(row, flag["id"])):
                print(f"Migration {table}.{column}: error at {row}, the column stays")
                return
    init_query(f"ALTER TABLE {table} DROP COLUMN {column}")
    print(f"Migration {table}.{column} -> flags done")


def diary_primary_key():
    """The first version created diary without a primary key, so a day could exist more than once.
    Duplicate days are merged into one, different texts are kept, separated by " / "."""
    if has_primary_key("diary"):
        return
    rows, err = universel_db_query("""
        SELECT d.user_id, d.date, d.diarytext FROM diary d
        JOIN (SELECT user_id, date FROM diary GROUP BY user_id, date HAVING COUNT(*) > 1) AS twice ON twice.user_id = d.user_id AND twice.date = d.date
    """, False)
    if err:
        print("Migration diary primary key: could not be read")
        return
    texts = {}
    for row in rows:
        texts.setdefault((row["user_id"], row["date"]), []).append(row["diarytext"])
    for (user_id, date), values in texts.items():
        values = [text for text in dict.fromkeys(values) if text]
        if len(values) > 1:
            values = [text for text in values if text != "Heute"]   # default text of "Heute hinzufügen"
        if run_queries([
            ("DELETE FROM diary WHERE user_id = %s AND date = %s", (user_id, date)),
            ("INSERT INTO diary (user_id, date, diarytext) VALUES (%s, %s, %s)", (user_id, date, " / ".join(values) or None)),
        ]):
            print(f"Migration diary primary key: error at {date}, the table stays without a key")
            return
    err = init_query("ALTER TABLE diary ADD PRIMARY KEY (user_id, date)")
    print(f"Migration diary primary key: {err}" if err else f"Migration diary primary key done, {len(texts)} duplicate days merged")


OLD_AUTH_TABLES = ["user", "member", "admin", "membersession", "adminsession", "adminveri", "client", "clientsession", "userrank"]

def accounts():
    """Older versions had user (email, sha512 password) plus member and admin with ids of their own,
    so admin 1 and member 1 saw the same entries. Now there is one account per email. Members keep
    their id and with it their entries, an admin keeps its id unless a member has it. The old hashes
    are wrapped in argon2 and replaced by a plain argon2 hash on the next login. The old sessions are
    not taken over, everyone logs in once more."""
    if not has_table("user"):
        return
    rows, err = universel_db_query("SELECT COUNT(*) AS n FROM account", False)
    if err:
        return
    if rows[0]["n"] == 0:
        users, err_user = universel_db_query("SELECT email, password FROM user", False)
        members, err_member = universel_db_query("SELECT id, email FROM member ORDER BY id", False) if has_table("member") else ([], False)
        admins, err_admin = universel_db_query("SELECT id, email FROM admin ORDER BY id", False) if has_table("admin") else ([], False)
        if err_user or err_member or err_admin:
            print("Migration accounts: the old tables could not be read")
            return
        passwords = {row["email"].lower(): row["password"] for row in users}
        accounts = {}   # id -> [email, old hash, role], None as id: the next free one
        by_email = {}
        moved = []
        for row in members:
            email = (row["email"] or "").lower()
            if email in passwords and email not in by_email:
                accounts[row["id"]] = [email, passwords[email], "member"]
                by_email[email] = row["id"]
        for row in admins:
            email = (row["email"] or "").lower()
            if email not in passwords:
                continue
            if email in by_email:
                accounts[by_email[email]][2] = "admin"
            elif row["id"] in accounts:
                moved.append((email, row["id"]))
                by_email[email] = None
            else:
                accounts[row["id"]] = [email, passwords[email], "admin"]
                by_email[email] = row["id"]
        new = [(None, email, passwords[email], "admin") for email, _ in moved]

        salt, _ = universel_db_query("SELECT salt FROM bvsystem", False) if has_table("bvsystem") else ([], False)
        default_hash = salt and hashlib.sha512(("admin" + salt[0]["salt"]).encode()).hexdigest()
        queries = []
        for id, email, old_hash, role in [(id, *values) for id, values in accounts.items()] + new:
            if old_hash == default_hash:
                # admin@admin.com / admin of the first start, with it anyone could set up the code for the admin
                password = secrets.token_urlsafe(12)
                print(f"Migration accounts: {email} still had the password admin, the new one is {password}")
                password_hash = auth.hash_password(password)
            else:
                password_hash = auth.LEGACY + auth.hasher.hash(old_hash)
            queries.append(("INSERT INTO account (id, email, password, role, created) VALUES (%s, %s, %s, %s, %s)", (id, email, password_hash, role, auth.now())))
        err = run_queries(queries)
        if err:
            print(f"Migration accounts: {err}, the old tables stay")
            return
        for email, old_id in moved:
            print(f"Migration accounts: admin {email} had the id {old_id} of a member and gets a new one, the entries with id {old_id} stay with the member")
        print(f"Migration accounts done, {len(queries)} accounts")
    for table in OLD_AUTH_TABLES:
        if has_table(table):
            init_query(f"DROP TABLE {table}")
    for column in ["adminkey", "adminprefix"]:
        if has_column("bvsystem", column):
            init_query(f"ALTER TABLE bvsystem DROP COLUMN {column}")


def unused_tables():
    """blockedip, errlog and requestlog were never written, log only had the visits of /login and /log, auth_log replaces it"""
    for table in ["blockedip", "errlog", "requestlog", "log"]:
        if has_table(table):
            init_query(f"DROP TABLE {table}")


def migrate():
    accounts()
    unused_tables()
    text_to_flags("food", "tags", "food", "SELECT id, user_id, tags FROM food WHERE tags IS NOT NULL AND tags != ''",
        "INSERT IGNORE INTO food_flag (food_id, flag_id) VALUES (%s, %s)", lambda row, flag_id: (row["id"], flag_id))
    text_to_flags("diary", "flags", "day", "SELECT user_id, date, flags FROM diary WHERE flags IS NOT NULL AND flags != ''",
        "INSERT IGNORE INTO diary_flag (user_id, date, flag_id) VALUES (%s, %s, %s)", lambda row, flag_id: (row["user_id"], row["date"], flag_id))
    # sleepid and eatid were always 1 and never read
    for column in ["sleepid", "eatid"]:
        if has_column("diary", column):
            init_query(f"ALTER TABLE diary DROP COLUMN {column}")
    # only after the flags are converted, merging keeps only the text
    diary_primary_key()
    if not has_column("skill", "position"):
        init_query("ALTER TABLE skill ADD COLUMN position int")
    # skills (user_id, skilltext, score) was never used, skill and skill_log replace it
    if has_table("skills"):
        rows, err = universel_db_query("SELECT COUNT(*) AS n FROM skills", False)
        if not err and rows[0]["n"] == 0:
            init_query("DROP TABLE skills")
