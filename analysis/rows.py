"""Analysis: correlate the values of the day and evening before a night with the sleep.

night.date is the day of waking up, so the night with date D goes with day, food and the diary flags of D - 1.
"""
from datetime import datetime, timedelta, time

MIN_COUNT = 3    # flags and locations that occur less often are ignored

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
    """TIME (timedelta from mysql) or time as hours, e.g. 21:30 -> 21.5"""
    if value is None:
        return None
    if isinstance(value, timedelta):
        return value.total_seconds() / 3600
    if isinstance(value, time):
        return value.hour + value.minute / 60
    return float(value)


def frequent(values) -> list:
    counts = {}
    for value in values:
        counts[value] = counts.get(value, 0) + 1
    return sorted(value for value, count in counts.items() if count >= MIN_COUNT)


def build_rows(nights:list, days:list, foods:list, diary:list) -> tuple:
    """One row per night with outcome and influence values.
    foods and diary have flags as a list of names, diary has one row per day with an entry."""
    days_by_date = {day["date"]: day for day in days}
    day_flags = {entry["date"]: set(entry["flags"]) for entry in diary}
    foods_by_date = {}
    for food in foods:
        foods_by_date.setdefault(food["date"], []).append(food)

    food_flags = frequent(flag for food in foods for flag in food["flags"])
    diary_flags = frequent(flag for entry in diary for flag in entry["flags"])
    locations = frequent(night["location"] for night in nights if night["location"])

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
            # hours from noon of the day before, so that 23:30 and 00:30 are next to each other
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
            eaten = {flag for food in evening_food for flag in food["flags"]}
            for flag in food_flags:
                row[f"food_{flag}"] = 1.0 if flag in eaten else 0.0
        if evening in day_flags:
            for flag in diary_flags:
                row[f"day_{flag}"] = 1.0 if flag in day_flags[evening] else 0.0
        if night["location"]:
            for loc in locations:
                row[f"location_{loc}"] = 1.0 if night["location"] == loc else 0.0
        rows.append(row)

    features = dict(FEATURES)
    features.update({f"food_{flag}": f"Gegessen: {flag}" for flag in food_flags})
    features.update({f"day_{flag}": f"Tag davor: {flag}" for flag in diary_flags})
    features.update({f"location_{loc}": f"Geschlafen: {loc}" for loc in locations})
    return rows, features

