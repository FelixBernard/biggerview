"""Auswertung: Werte vom Tag und Abend vor einer Nacht gegen den Schlaf korrelieren.

night.date ist der Tag des Aufwachens. Zur Nacht mit date D gehören also day und food von D - 1.
"""
from datetime import datetime, timedelta, time

MIN_COUNT = 3    # Tags und Orte, die seltener vorkommen, werden ignoriert

OUTCOMES = {
    "quality": "Schlafqualität",
    "rested": "Erholt",
    "sleep_minutes": "Schlafdauer",
    "latency": "Einschlafdauer",
    "wakeups": "Wach geworden",
    "mood_next": "Stimmung am Tag danach",
}

FEATURES = {
    "mood": "Stimmung",
    "energy": "Energie",
    "stress": "Stress",
    "weight": "Gewicht",
    "sport_minutes": "Sport (min)",
    "sport_end": "Sport bis (Uhrzeit)",
    "caffeine": "Koffein (Tassen)",
    "last_caffeine": "Letztes Koffein (Uhrzeit)",
    "alcohol": "Alkohol",
    "nap_minutes": "Mittagsschlaf (min)",
    "sick": "Krank",
    "last_food": "Letztes Essen (Uhrzeit)",
    "meals": "Mahlzeiten",
    "last_food_size": "Größe letzte Mahlzeit",
    "bedtime": "Ins Bett (Uhrzeit)",
}


def hours(value):
    """TIME (timedelta aus mysql) oder time als Stunden, z.B. 21:30 -> 21.5"""
    if value is None:
        return None
    if isinstance(value, timedelta):
        return value.total_seconds() / 3600
    if isinstance(value, time):
        return value.hour + value.minute / 60
    return float(value)


def build_rows(nights:list, days:list, foods:list) -> tuple:
    """Eine Zeile pro Nacht mit Ergebnis- und Einflusswerten."""
    days_by_date = {day["date"]: day for day in days}
    foods_by_date = {}
    for food in foods:
        foods_by_date.setdefault(food["date"], []).append(food)

    tag_counts, location_counts = {}, {}
    for food in foods:
        for tag in split_tags(food["tags"]):
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
    for night in nights:
        if night["location"]:
            location_counts[night["location"]] = location_counts.get(night["location"], 0) + 1
    tags = sorted(tag for tag, count in tag_counts.items() if count >= MIN_COUNT)
    locations = sorted(loc for loc, count in location_counts.items() if count >= MIN_COUNT)

    rows = []
    for night in nights:
        evening = night["date"] - timedelta(days=1)
        day = days_by_date.get(evening, {})
        next_day = days_by_date.get(night["date"], {})
        evening_food = sorted(foods_by_date.get(evening, []), key=lambda f: f["time"])

        sleep_minutes = None
        if night["bedtime"] and night["waketime"]:
            sleep_minutes = (night["waketime"] - night["bedtime"]).total_seconds() / 60 - (night["latency"] or 0)

        row = {
            "date": night["date"],
            "quality": night["quality"],
            "rested": night["rested"],
            "sleep_minutes": sleep_minutes,
            "latency": night["latency"],
            "wakeups": night["wakeups"],
            "mood_next": next_day.get("mood"),
            # Stunden ab 12 Uhr am Vortag, damit 23:30 und 00:30 nebeneinander liegen
            "bedtime": (night["bedtime"] - datetime.combine(evening, time(12))).total_seconds() / 3600 + 12 if night["bedtime"] else None,
            "last_food": hours(evening_food[-1]["time"]) if evening_food else None,
            "meals": len(evening_food) if evening_food else None,
            "last_food_size": evening_food[-1]["size"] if evening_food else None,
        }
        for key in ["mood", "energy", "stress", "weight", "sport_minutes", "caffeine", "alcohol", "nap_minutes", "sick"]:
            row[key] = None if day.get(key) is None else float(day[key])
        row["sport_end"] = hours(day.get("sport_end"))
        row["last_caffeine"] = hours(day.get("last_caffeine"))
        if evening_food:
            evening_tags = {tag for food in evening_food for tag in split_tags(food["tags"])}
            for tag in tags:
                row[f"tag_{tag}"] = 1.0 if tag in evening_tags else 0.0
        if night["location"]:
            for loc in locations:
                row[f"location_{loc}"] = 1.0 if night["location"] == loc else 0.0
        rows.append(row)

    features = dict(FEATURES)
    features.update({f"tag_{tag}": f"Abends gegessen: {tag}" for tag in tags})
    features.update({f"location_{loc}": f"Geschlafen: {loc}" for loc in locations})
    return rows, features


def split_tags(tags) -> list:
    return [tag.strip().lower() for tag in (tags or "").split(",") if tag.strip()]
