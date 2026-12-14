"""Kern: drei Verfahren für „niedrigste gemeinsame Vorgesetzte Stelle“ (lowest common ancestor, LCA) mit Zähler.

Eingabe ist das Elternfeld `par` (par[0] = -1, par[i] < i). **Zähleinheit: Feldzugriff** = Lesen oder Schreiben eines Eintrags in einem Hilfsfeld (Elternfeld, Tiefen, Kinderstruktur,
Euler-Folge, Tabellen). Lokale Variablen, der Stapel der Tiefensuche und das Verzeichnis der Tabellenstufen (die Liste der Stufen) zählen nicht. Der Zähler `z` (Zaehler) hängt
unmittelbar neben jedem Zugriff; `tests/referenz.py` zählt dieselben Zugriffe mit einer zählenden Listenklasse (anderer Weg) und `tests/test_kosten.py` prüft beide gegen geschlossene Formeln.

Jede Einheit ist eine Funktion mit ausdrücklichen Ein- und Ausgaben (DEMO-PLAYBOOK §1b):
  tiefen_zaehlen, kinderstruktur_aufbauen, euler_folge_aufbauen, sparse_aufbauen, log_tabelle_aufbauen,
  naiv_aufbauen / naiv_anfrage, lifting_aufbauen / lifting_anfrage, euler_aufbauen / euler_anfrage."""

from __future__ import annotations


class Zaehler:
    """Zähler der Feldzugriffe: `lesen`, `schreiben`, Summe in `summe`."""

    __slots__ = ("lesen", "schreiben")

    def __init__(self) -> None:
        self.lesen = 0
        self.schreiben = 0

    @property
    def summe(self) -> int:
        return self.lesen + self.schreiben


# ---------------------------------------------------------------- gemeinsame Einheit: Tiefen
def tiefen_zaehlen(par, z: Zaehler) -> list[int]:
    """Tiefenfeld: dep[0] = 0, dep[i] = dep[par[i]] + 1. Je Knoten 3 Zugriffe (par lesen, dep lesen, dep schreiben)."""
    n = len(par)
    dep = [0] * n
    for i in range(1, n):
        dep[i] = dep[par[i]] + 1
        z.lesen += 2
        z.schreiben += 1
    return dep


# ---------------------------------------------------------------- naiv
def naiv_aufbauen(par, z: Zaehler) -> dict:
    """Vorberechnung des naiven Verfahrens: nur das Tiefenfeld, 3(n-1) Zugriffe."""
    return {"par": par, "dep": tiefen_zaehlen(par, z)}


def naiv_anfrage(S: dict, u: int, v: int, z: Zaehler) -> int:
    """Erst den tieferen Knoten auf die Tiefe des anderen heben, dann beide gemeinsam hochlaufen. Kosten genau 2 + Abstand(u, v)."""
    par, dep = S["par"], S["dep"]
    du, dv = dep[u], dep[v]
    z.lesen += 2
    while du > dv:
        u = par[u]
        du -= 1
        z.lesen += 1
    while dv > du:
        v = par[v]
        dv -= 1
        z.lesen += 1
    while u != v:
        u = par[u]
        v = par[v]
        z.lesen += 2
    return u


# ---------------------------------------------------------------- Binary Lifting
def lifting_aufbauen(par, z: Zaehler) -> dict:
    """Sprungtabelle: up[k][v] = der 2^k-te Vorfahr von v (die Wurzel zeigt auf sich selbst). Stufenzahl L = Bitlänge der größten Tiefe (mindestens 1).

    Vorberechnung 3nL + 3n - 3 Zugriffe."""
    n = len(par)
    dep = tiefen_zaehlen(par, z)
    hoechst = 0
    for i in range(n):
        d = dep[i]
        z.lesen += 1
        if d > hoechst:
            hoechst = d
    L = max(1, hoechst.bit_length())
    up0 = [0] * n
    for i in range(n):
        p = par[i]
        z.lesen += 1
        up0[i] = p if p >= 0 else 0
        z.schreiben += 1
    up = [up0]
    for _ in range(1, L):
        prev, cur = up[-1], [0] * n
        for v in range(n):
            cur[v] = prev[prev[v]]
            z.lesen += 2
            z.schreiben += 1
        up.append(cur)
    return {"dep": dep, "up": up, "L": L}


def lifting_anfrage(S: dict, u: int, v: int, z: Zaehler, stufen: int | None = None) -> int:
    """Tieferen Knoten um die Tiefendifferenz heben (je 1 Zugriff je gesetztem Bit), dann von der höchsten Stufe abwärts springen, solange die Vorfahren verschieden sind.

    `stufen` (nur für Tests mit absichtlichem Fehler) kürzt die Stufenzahl der Suche."""
    up, dep, L = S["up"], S["dep"], S["L"] if stufen is None else stufen
    du, dv = dep[u], dep[v]
    z.lesen += 2
    if du < dv:
        u, v, du, dv = v, u, dv, du
    diff, k = du - dv, 0
    while diff:
        if diff & 1:
            u = up[k][u]
            z.lesen += 1
        diff >>= 1
        k += 1
    if u == v:
        return u
    for k in range(L - 1, -1, -1):
        a, b = up[k][u], up[k][v]
        z.lesen += 2
        if a != b:
            u, v = a, b
    z.lesen += 1
    return up[0][u]


# ---------------------------------------------------------------- Euler-Tour des Baums + Sparse Table
def kinderstruktur_aufbauen(par, z: Zaehler):
    """Kinderlisten flach (Zählsortierung): `start[p] .. start[p+1]-1` sind die Einträge von `flach` für die Kinder von p, in Indexreihenfolge. 12n - 7 Zugriffe."""
    n = len(par)
    cnt = [0] * (n + 1)
    for i in range(1, n):
        p = par[i]
        cnt[p + 1] = cnt[p + 1] + 1
        z.lesen += 2
        z.schreiben += 1
    for i in range(1, n + 1):
        cnt[i] = cnt[i] + cnt[i - 1]
        z.lesen += 2
        z.schreiben += 1
    nxt = [0] * n
    for i in range(n):
        nxt[i] = cnt[i]
        z.lesen += 1
        z.schreiben += 1
    flach = [0] * max(1, n - 1)
    for i in range(1, n):
        p = par[i]
        k = nxt[p]
        flach[k] = i
        nxt[p] = k + 1
        z.lesen += 2
        z.schreiben += 2
    return cnt, flach


def euler_folge_aufbauen(par, dep, z: Zaehler):
    """Euler-Tour des Baums (Besuchsfolge der Tiefensuche mit Wiederkehr): 2n-1 Einträge, jeder als Schlüssel Tiefe · n + Knoten, damit das Minimum über einen Bereich den
    Knoten mit der kleinsten Tiefe (und bei Gleichstand dem kleinsten Namen) liefert. Dazu `first[v]`: erstes Auftreten von v. Iterativ (kein Rekursionslimit).

    Rückgabe (euler, first, m). Zugriffe: 12n - 7 für die Kinderstruktur plus 9n - 4 für die Folge selbst."""
    n = len(par)
    cnt, flach = kinderstruktur_aufbauen(par, z)
    m = 2 * n - 1
    euler, first = [0] * m, [0] * n
    first[0] = 0
    euler[0] = dep[0] * n
    z.lesen += 1
    z.schreiben += 2
    pos = 1
    stapel_u, stapel_i = [0], [cnt[0]]
    z.lesen += 1
    while stapel_u:
        u, i = stapel_u[-1], stapel_i[-1]
        z.lesen += 1                       # cnt[u + 1]
        if i < cnt[u + 1]:
            v = flach[i]
            stapel_i[-1] = i + 1
            first[v] = pos
            euler[pos] = dep[v] * n + v
            pos += 1
            stapel_u.append(v)
            stapel_i.append(cnt[v])
            z.lesen += 3                   # flach[i], dep[v], cnt[v]
            z.schreiben += 2               # first[v], euler[pos]
        else:
            stapel_u.pop()
            stapel_i.pop()
            if stapel_u:
                w = stapel_u[-1]
                euler[pos] = dep[w] * n + w
                pos += 1
                z.lesen += 1               # dep[w]
                z.schreiben += 1           # euler[pos]
    return euler, first, m


def sparse_aufbauen(euler, z: Zaehler):
    """Sparse Table: Stufe k, Eintrag i = Minimum der 2^k Einträge ab i. Stufenlängen m - 2^k + 1; je Eintrag 3 Zugriffe (2 lesen, 1 schreiben)."""
    m = len(euler)
    tab = [euler]
    k = 1
    while (1 << k) <= m:
        prev, half, laenge = tab[-1], 1 << (k - 1), m - (1 << k) + 1
        cur = [0] * laenge
        for i in range(laenge):
            a, b = prev[i], prev[i + half]
            cur[i] = a if a < b else b
            z.lesen += 2
            z.schreiben += 1
        tab.append(cur)
        k += 1
    return tab


def log_tabelle_aufbauen(m: int, z: Zaehler):
    """lg[i] = ⌊log2 i⌋ für i = 1 .. m (lg[0] ungenutzt); m Schreibzugriffe und m Lesezugriffe."""
    lg = [0] * (m + 2)
    for i in range(2, m + 2):
        lg[i] = lg[i >> 1] + 1
        z.lesen += 1
        z.schreiben += 1
    return lg


def euler_aufbauen(par, z: Zaehler) -> dict:
    """Vorberechnung Euler-Tour + Sparse Table: Tiefen, Euler-Folge (mit Kinderstruktur), Tabelle, Logarithmen. 28n - 16 + 3·Summe_k (m - 2^k + 1) Zugriffe, m = 2n - 1."""
    n = len(par)
    dep = tiefen_zaehlen(par, z)
    euler, first, m = euler_folge_aufbauen(par, dep, z)
    tab = sparse_aufbauen(euler, z)
    lg = log_tabelle_aufbauen(m, z)
    return {"n": n, "first": first, "tab": tab, "lg": lg, "m": m}


def euler_anfrage(S: dict, u: int, v: int, z: Zaehler, tauschen: bool = True) -> int:
    """Minimum über [erstes Auftreten von u, erstes Auftreten von v] mit zwei sich überlappenden Bereichen der Länge 2^k. Immer 5 Zugriffe (durch den Bau festgelegt).

    `tauschen=False` (nur für Tests mit absichtlichem Fehler) lässt die Ordnung der beiden Positionen weg."""
    first, tab, lg, n = S["first"], S["tab"], S["lg"], S["n"]
    fu, fv = first[u], first[v]
    if tauschen and fu > fv:
        fu, fv = fv, fu
    k = lg[max(fv - fu + 1, 1)]
    a = tab[k][fu]
    b = tab[k][max(fu, fv - (1 << k) + 1)]
    z.lesen += 5
    return (a if a < b else b) % n
