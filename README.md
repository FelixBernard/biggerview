# BiggerView

This project is for the bigger view in your life.
We all know that little but static progress is the key to become the best version of yourself and i want to make that visible for all topics in life. Programing, social knowlegde, cooking and everything you want.

I recommand to use the docker to run this app.

# Setup

## Bottomup Docker

I recommand docker for easy installing, maintaining and seperation

To use docker get the docker_compose_example.yml file and change the root db password and the user db password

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
docker compose -f docker_compose.yml exec web python3 system_setup.py set_password
```

The second command asks for an email and a new password. Run it for `admin@admin.com` right after the first start, otherwise anyone can log in with `admin`.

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

With docker take the docker_compose_example_without_db (!) file again, activate auth_with_password

## Already got a MySQL or MariaDB DB and not Docker

1. take this repo code
2. make a venv and `pip install -r requirements.txt`
3. set the env variables `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` (see `bash/env_var_bash.bash` or `bash/env_var_win.ps1`)
4. run `python system_setup.py create_db` once if the database does not exist yet
5. run `python main.py`

On first start the tables are created and an admin `admin@admin.com` / `admin` is set up.

# Technical Deepdive

```
main.py             Flask app, registriert views und api
views.py            Seiten
api/                JSON-Endpoints unter /api, ein Modul pro Bereich
  helpers.py        Login-Decorator, Eingaben prüfen, Antworten
analysis/           Auswertung: rows.py baut die Tabelle pro Nacht, stats.py rechnet
sql/                db.py Verbindung, init.py Tabellen, migrate.py Umstellungen alter DBs, sql.py Nutzer, Logs, Flags
scripts/, user/     Login, Sessions, Hilfsfunktionen
static/js/lib/      von mehreren Seiten genutzt (post, Menü, Flags, Mahlzeiten, Skills)
static/js/pages/    ein Skript pro Seite
static/css/         base.css, components.css, pages/ für einzelne Seiten
templates/main/parts/  Bausteine für mehrere Seiten
```

`night.date` ist der Tag, an dem man aufgewacht ist. Was den Schlaf beeinflusst, steht also beim Vortag.

Flags gibt es für Diary-Tage (`scope = 'day'`) und Mahlzeiten (`scope = 'food'`), verknüpft über `diary_flag` und `food_flag`. Die Analyse nimmt jedes Flag, das mindestens dreimal vorkommt, als eigenen Wert.

Skills (`skill`) bekommen in `skill_log` pro Tag einen Eintrag mit 1 bis 3 Punkten. Das Level kommt aus der Summe der Punkte: von Level n auf n+1 braucht man 5·n Punkte (`skill_level` in `static/js/lib/skills.js`). Archivierte Skills behalten ihre Einträge, tauchen aber beim Eintragen nicht mehr auf.

Über `skill_link` zählt ein Skill für andere mit, z.B. Algorithmen für Programmieren und Uni. Ein Skill bekommt die Punkte aller Skills dazu, die für ihn zählen, ohne Obergrenze pro Tag (`CONTRIB` in `api/skills.py`). Es gibt nur eine Ebene: Ein Skill, für den andere zählen, kann selbst für keinen zählen. Notizen zu einem Skill stehen in `skill_note`, angezeigt auf `/skills/<id>`.
