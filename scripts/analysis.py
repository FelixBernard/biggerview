"""Auswertung: Werte vom Tag und Abend vor einer Nacht gegen den Schlaf korrelieren.

night.date ist der Tag des Aufwachens. Zur Nacht mit date D gehören also day und food von D - 1.
"""
import math
from datetime import datetime, timedelta, time

MIN_N = 3        # darunter wird keine Korrelation berechnet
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


def pearson(xs:list, ys:list):
    pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    n = len(pairs)
    if n < MIN_N:
        return None, n
    mean_x = sum(x for x, _ in pairs) / n
    mean_y = sum(y for _, y in pairs) / n
    cov = sum((x - mean_x) * (y - mean_y) for x, y in pairs)
    var_x = sum((x - mean_x) ** 2 for x, _ in pairs)
    var_y = sum((y - mean_y) ** 2 for _, y in pairs)
    if var_x == 0 or var_y == 0:
        return None, n
    return cov / math.sqrt(var_x * var_y), n


def p_value(r:float, n:int) -> float:
    """Zweiseitiger p-Wert für r über die t-Verteilung mit n - 2 Freiheitsgraden."""
    if n <= 2:
        return 1.0
    if abs(r) >= 1:
        return 0.0
    df = n - 2
    t = r * math.sqrt(df / (1 - r * r))
    return incomplete_beta(df / 2, 0.5, df / (df + t * t))


def incomplete_beta(a:float, b:float, x:float) -> float:
    """Regularisierte unvollständige Betafunktion I_x(a, b), Kettenbruch nach Numerical Recipes."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x > (a + 1) / (a + b + 2):
        return 1.0 - incomplete_beta(b, a, 1 - x)
    tiny = 1e-30
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    f = d
    for m in range(1, 200):
        for numerator in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                          -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + numerator * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + numerator / c
            c = c if abs(c) > tiny else tiny
            f *= c * d
        if abs(c * d - 1.0) < 1e-12:
            break
    return front * f / a


def correlations(rows:list, features:dict) -> list:
    """r, n und p für jedes Paar aus Einfluss und Ergebnis, q nach Benjamini-Hochberg über alle Paare."""
    results = []
    for outcome in OUTCOMES:
        ys = [row.get(outcome) for row in rows]
        for feature in features:
            r, n = pearson([row.get(feature) for row in rows], ys)
            if r is not None:
                results.append({"feature": feature, "outcome": outcome, "r": r, "n": n, "p": p_value(r, n)})

    # Viele Tests gleichzeitig: ohne Korrektur ist jeder zwanzigste Zufallstreffer "signifikant"
    ranked = sorted(range(len(results)), key=lambda i: results[i]["p"])
    q_min = 1.0
    for rank in range(len(ranked), 0, -1):
        index = ranked[rank - 1]
        q_min = min(q_min, results[index]["p"] * len(results) / rank)
        results[index]["q"] = q_min
    return results
