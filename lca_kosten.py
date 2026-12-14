"""Kostenmodell: Zugriffe je Anfrage und Vorberechnung in geschlossener Form, für große Bäume schnell (numpy) ausgewertet.

Die Formeln sind keine Anpassungen, sondern Rechenvorschriften des Kerns `lca_verfahren` (Zähleinheit Feldzugriff); `tests/test_kosten.py` prüft sie an allen Paaren kleiner Bäume gegen die
gezählten Zugriffe des Kerns und der zählenden Listenklasse in `tests/referenz.py`:
  Anfrage naiv       2 + Abstand(u, v)
  Anfrage Lifting    2 + (Zahl der Einsen in der Binärdarstellung von |Tiefe u - Tiefe v|) + [kein Vorfahr des anderen] · (2L + 1)   (L = Stufenzahl)
  Anfrage Euler      5 (durch den Bau festgelegt, keine Messung)
  Vorberechnung      naiv 3(n-1) · Lifting 3nL + 3n - 3 · Euler 28n - 16 + 3·Summe_k (m - 2^k + 1) mit m = 2n - 1 (alle Zugriffe)
Die Antworten der Paare (LCA) liefert hier eine vektorisierte Sprungtabelle; sie dient der Auswertung und wird im Test gegen die Vorfahrenmengen der Definition geprüft."""

from __future__ import annotations

import numpy as np

import lca_constants as C
from lca_baeume import erzeuge, tiefen
from lca_rng import SplitMix64


def sigma(n: int) -> int:
    """Summe der Stufenlängen der Sparse Table über die Stufen k = 1 .. K (K = ⌊log2 m⌋, m = 2n - 1): Summe_k (m - 2^k + 1)."""
    m = 2 * n - 1
    K = m.bit_length() - 1
    return sum(m - (1 << k) + 1 for k in range(1, K + 1))


def stufenzahl(hoechste_tiefe: int) -> int:
    """Stufenzahl L des Binary Lifting: Bitlänge der größten Tiefe, mindestens 1."""
    return max(1, int(hoechste_tiefe).bit_length())


def vorberechnung(n: int, L: int, zaehlweise: str) -> dict:
    """Zugriffe der Vorberechnung je Verfahren für die Zählweise (`lca_constants.ZAEHLWEISEN`).

    „alle Zugriffe“: Lesen + Schreiben, wie der Kern zählt. „nur Schreibzugriffe“: Schreiben allein (Platz). „Faustregel“: Tabelleneinträge je 3 Zugriffe, ohne Kinderstruktur und ohne
    das Lesen der Tiefen in der Euler-Tour: naiv 3n, Lifting 3nL + n, Euler 4n + 2m + 1 + 3·Summe."""
    m = 2 * n - 1
    s = sigma(n)
    if zaehlweise == "alle Zugriffe":
        return {"naiv": 3 * (n - 1), "lifting": 3 * n * L + 3 * n - 3, "euler": 28 * n - 16 + 3 * s}
    if zaehlweise == "nur Schreibzugriffe":
        return {"naiv": n - 1, "lifting": n * L + n - 1, "euler": 11 * n - 6 + s}
    if zaehlweise == "Faustregel":
        return {"naiv": 3 * n, "lifting": 3 * n * L + n, "euler": 4 * n + 2 * m + 1 + 3 * s}
    raise ValueError(f"unbekannte Zählweise: {zaehlweise}")


def euler_je_knoten(n: int) -> float:
    """Gezählte Vorberechnung der Euler-Tour + Sparse Table je Knoten (alle Zugriffe); wächst mit log n."""
    return vorberechnung(n, 1, "alle Zugriffe")["euler"] / n


def break_even(pre_a: float, mean_a: float, pre_b: float, mean_b: float):
    """Q*: ab wie vielen Anfragen Verfahren a (mit Vorberechnung) insgesamt höchstens so viel kostet wie Verfahren b.

    Q* = (Vorberechnung a - Vorberechnung b) ÷ (Zugriffe je Anfrage b - Zugriffe je Anfrage a), reell; None heißt „nie“ (a spart je Anfrage nichts oder b hat die kleinere Vorberechnung
    und gleichzeitig die billigere Anfrage nicht), 0.0 heißt „von Anfang an“."""
    if pre_a <= pre_b and mean_a <= mean_b:
        return 0.0
    if mean_a >= mean_b:
        return None
    return (pre_a - pre_b) / (mean_b - mean_a)


# ---------------------------------------------------------------- schnelle Hilfsfelder und Paare
class Hilfsfelder:
    """Tiefen und Sprungtabelle als numpy-Felder für die Auswertung vieler Paare."""

    __slots__ = ("n", "dep", "up", "L")

    def __init__(self, par) -> None:
        self.n = len(par)
        dep = tiefen(par)
        self.dep = np.asarray(dep, dtype=np.int64)
        self.L = stufenzahl(max(dep))
        up0 = np.asarray(par, dtype=np.int64)
        up0[0] = 0
        self.up = np.empty((self.L, self.n), dtype=np.int64)
        self.up[0] = up0
        for k in range(1, self.L):
            self.up[k] = self.up[k - 1][self.up[k - 1]]


def lca_vektor(h: Hilfsfelder, us, vs):
    """LCA für viele Paare zugleich (Sprungtabelle, vektorisiert)."""
    us, vs = np.asarray(us, dtype=np.int64), np.asarray(vs, dtype=np.int64)
    du, dv = h.dep[us], h.dep[vs]
    tauschen = du < dv
    a = np.where(tauschen, vs, us)           # a ist der tiefere Knoten
    b = np.where(tauschen, us, vs)
    diff = np.abs(du - dv)
    for k in range(h.L):
        a = np.where(((diff >> k) & 1) == 1, h.up[k][a], a)
    for k in range(h.L - 1, -1, -1):
        ua, ub = h.up[k][a], h.up[k][b]
        verschieden = ua != ub
        a = np.where(verschieden, ua, a)
        b = np.where(verschieden, ub, b)
    return np.where(a == b, a, h.up[0][a])


def einsen(x):
    """Zahl der Einsen in der Binärdarstellung (vektorisiert, ohne np.bitwise_count: das gibt es erst ab numpy 2)."""
    x = np.asarray(x, dtype=np.int64)
    out = np.zeros_like(x)
    k = 0
    while (x >> k).any():
        out += (x >> k) & 1
        k += 1
    return out


def paar_kosten(h: Hilfsfelder, us, vs) -> dict:
    """Zugriffe je Anfrage und Verfahren für die Paare (us, vs) als Felder, dazu die LCA und der Abstand."""
    us, vs = np.asarray(us, dtype=np.int64), np.asarray(vs, dtype=np.int64)
    lca = lca_vektor(h, us, vs)
    du, dv, dl = h.dep[us], h.dep[vs], h.dep[lca]
    abstand = du + dv - 2 * dl
    vorfahr = (lca == us) | (lca == vs)
    return {
        "lca": lca, "abstand": abstand,
        "naiv": 2 + abstand,
        "lifting": 2 + einsen(np.abs(du - dv)) + np.where(vorfahr, 0, 2 * h.L + 1),
        "euler": np.full(len(us), 5, dtype=np.int64),
    }


def ziehe_paare(n: int, rng, anzahl: int):
    """`anzahl` Paare (u, v), beide gleichverteilt unter 0..n-1 (mit Zurücklegen, u = v möglich), abwechselnd gezogen."""
    us, vs = [], []
    for _ in range(anzahl):
        us.append(rng.below(n))
        vs.append(rng.below(n))
    return us, vs


def mittel_se(x) -> tuple[float, float]:
    """Mittel und Standardfehler des Mittels (Stichprobe, ddof = 1; bei einem Wert 0)."""
    x = np.asarray(x, dtype=np.float64)
    if len(x) < 2:
        return float(x.mean()), 0.0
    return float(x.mean()), float(x.std(ddof=1) / np.sqrt(len(x)))


def baum_messung(form: str, n: int, seed_baum: int, seed_anfrage: int, t: int, paare: int = C.PAARE) -> dict:
    """Ein Baum (Zufalls-Seed seed_baum · 1000 + t) mit `paare` Anfragen (Zufalls-Seed seed_anfrage · 1000 + t): Mittel und Standardfehler je Verfahren, Vorberechnung je Zählweise."""
    par = erzeuge(form, n, SplitMix64(seed_baum * C.SEED_FAKTOR + t))
    h = Hilfsfelder(par)
    us, vs = ziehe_paare(n, SplitMix64(seed_anfrage * C.SEED_FAKTOR + t), paare)
    k = paar_kosten(h, us, vs)
    mean, se = {}, {}
    for v in C.VERFAHREN:
        mean[v], se[v] = mittel_se(k[v])
    return {
        "t": t, "hoechste_tiefe": int(h.dep.max()), "L": h.L, "paare": paare,
        "mean": mean, "se": se, "abstand_mean": float(k["abstand"].mean()),
        "pre": {zw: vorberechnung(n, h.L, zw) for zw in C.ZAEHLWEISEN},
    }
