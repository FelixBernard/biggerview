# BiggerView

This project is for the bigger view in your life.
We all know that little but steady progress is the key to becoming the best version of yourself, and I want to make that visible for all topics in life. Programming, social knowledge, cooking and everything you want.

I recommend Docker to run this app.

# Setup

## Bottomup Docker

Docker makes installing, maintaining and separating easy.

To use Docker, get the docker_compose_example.yml file and change the root db password and the user db password.

```
docker build -t biggerviewtest ./
docker compose -f ./docker_compose_example.yml up
```

The app runs on port 8099 in the container (3298 on the host in the compose files).

## On a server

```
git clone https://github.com/FelixBernard/biggerview.git
cd biggerview
```

Put your own passwords into a `.env` next to `docker_compose.yml` before the first start. MariaDB only reads them when it creates the database, later changes in `.env` do not change the database passwords.

```
DB_PASSWORD=...
DB_ROOT_PASSWORD=...
```

```
docker compose -f docker_compose.yml up -d --build
docker compose -f docker_compose.yml logs web | grep "Admin created"
```

The first start creates the admin `admin@admin.com` with a random password and prints it to the log. On the first login the admin sets up an authenticator app (Google Authenticator, Aegis, Passwords on the iPhone, ...), after that every admin login asks for its code. Change the password on `/profile`.

The app listens on port 3298, MariaDB only on 127.0.0.1:3307. For HTTPS put a reverse proxy (Caddy, nginx) in front of port 3298.

### Updating

```
docker compose -f docker_compose.yml exec -T db sh -c 'mariadb-dump -u root -p"$MARIADB_ROOT_PASSWORD" biggerview' > backup-$(date +%F).sql
git pull
docker compose -f docker_compose.yml up -d --build
```

The data is in the `mariadb_data` volume and survives rebuilds and `docker compose down`, only `down -v` deletes it. Changes to the tables run on start (`sql/migrate.py`).

Restoring a backup:

```
docker compose -f docker_compose.yml exec -T db sh -c 'mariadb -u root -p"$MARIADB_ROOT_PASSWORD" biggerview' < backup-2026-01-01.sql
```

### From MySQL to MariaDB

Older versions used MySQL 8.0. MariaDB needs about a quarter of the RAM, but cannot open the old `mysql_data` volume, so the data moves over with a dump. Logins stay valid.

```
docker compose -f docker_compose.yml exec -T db sh -c 'mysqldump -u root -p"$MYSQL_ROOT_PASSWORD" biggerview' > mysql-backup.sql
docker compose -f docker_compose.yml down
git pull
docker compose -f docker_compose.yml up -d --wait db
docker compose -f docker_compose.yml exec -T db sh -c 'mariadb -u root -p"$MARIADB_ROOT_PASSWORD" biggerview' < mysql-backup.sql
docker compose -f docker_compose.yml up -d --build
```

The old volume stays until you delete it with `docker volume rm biggerview_mysql_data`.

## Already got a MySQL or MariaDB DB

With Docker take `docker_compose_example_without_db.yml` and set `DB_HOST`, `DB_USER`, `DB_PASSWORD` and `DB_NAME` to your database.

## Already got a MySQL or MariaDB DB and not Docker

1. take this repo code
2. make a venv and `pip install -r requirements.txt`
3. set the env variables `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` (see `bash/env_var_bash.bash` or `bash/env_var_win.ps1`)
4. run `python system_setup.py create_db` once if the database does not exist yet
5. run `python main.py`

On first start the tables are created and the admin `admin@admin.com` is set up, its password is printed once.

## Accounts

There are members and admins. Admins log in with a code from an authenticator app as well and manage the accounts on `/admin`: create them, change the role, reset the password or the app, log out devices, delete an account with all its entries. With Docker put `docker compose -f docker_compose.yml exec web` in front of these:

```
python3 system_setup.py set_password    # new password, logs out all devices of the account
python3 system_setup.py reset_2fa       # lost phone: the admin sets up the app again on the next login
python3 system.py                       # then "new member" or "new admin"
```

# Technical Deepdive

```
main.py             Flask app, registers views and api
views.py            pages
api/                JSON endpoints under /api, one module per area
  helpers.py        login decorator, input checks, responses
analysis/           rows.py builds the table per night, stats.py does the math
sql/                db.py connection, init.py tables, migrate.py changes to old databases, sql.py users, logs, flags
scripts/auth.py     passwords, sessions, limit on failed logins
scripts/totp.py     codes from authenticator apps (RFC 6238)
static/js/lib/      used by several pages (post, menus, flags, meals, skills)
static/js/pages/    one script per page
static/css/         base.css, components.css, pages/ for single pages
templates/main/parts/  pieces used by several pages
```

Passwords are stored with argon2id. The cookie `bv_session` holds a random token, `account_session` only its sha256; a session runs out 90 days after its last use. `account.id` is the `user_id` of all entries. After 10 failed logins for an email or 30 for an IP within 15 minutes, further logins are refused until the 15 minutes are over (`auth_log`).

`night.date` is the day you woke up. Whatever influences the sleep is stored on the day before.

Flags exist for diary days (`scope = 'day'`) and meals (`scope = 'food'`), linked through `diary_flag` and `food_flag`. The analysis uses every flag that occurs at least three times as a value of its own.

Skills (`skill`) get one entry per day with 1 to 3 points in `skill_log`. The level comes from the sum of the points: from level n to n+1 it takes 5·n points (`skill_level` in `static/js/lib/skills.js`). Archived skills keep their entries but no longer show up for new entries. The day list is sorted by dragging the colored dots, the order is stored in `skill.position`.

Through `skill_link` a skill counts for others, e.g. Algorithmen for Programmieren and Uni. A skill gets the points of all skills that count for it on top, without a daily cap (`CONTRIB` in `api/skills.py`). There is only one level: a skill that others count for cannot count for another one itself. Notes on a skill are in `skill_note` and shown on `/skills/<id>`.
