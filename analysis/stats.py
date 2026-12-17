"""Pearson-Korrelation mit p-Wert und Benjamini-Hochberg-Korrektur, ohne externe Abhängigkeiten."""
import math

MIN_N = 3    # darunter wird keine Korrelation berechnet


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


def correlations(rows:list, features:dict, outcomes:dict) -> list:
    """r, n und p für jedes Paar aus Einfluss und Ergebnis, q nach Benjamini-Hochberg über alle Paare."""
    results = []
    for outcome in outcomes:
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
