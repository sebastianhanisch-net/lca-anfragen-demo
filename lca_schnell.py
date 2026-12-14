"""Die drei Verfahren in gewöhnlichem Python ohne Zähler, so geschrieben, wie man sie ohne Messabsicht schreiben würde (nur für die Wanduhr-Messung in `tools/lca_make_tables.py`).

Dieselben Antworten wie der Kern `lca_verfahren` (Test `tests/test_schnell.py` gegen die Vorfahrenmengen der Definition); keine Zählung, kein numpy: reines Python, damit
„Zugriffe“ und „Sekunden“ am selben Verfahren in derselben Sprache verglichen werden. Die Zeiten gelten für den Rechner und die Python-Version der Messung (Verteilung, keine Konstante)."""

from __future__ import annotations


def tiefen(par):
    dep = [0] * len(par)
    for i in range(1, len(par)):
        dep[i] = dep[par[i]] + 1
    return dep


# ---------------------------------------------------------------- naiv
def naiv_aufbauen(par):
    return par, tiefen(par)


def naiv_anfrage(S, u, v):
    par, dep = S
    du, dv = dep[u], dep[v]
    while du > dv:
        u = par[u]
        du -= 1
    while dv > du:
        v = par[v]
        dv -= 1
    while u != v:
        u = par[u]
        v = par[v]
    return u


# ---------------------------------------------------------------- Binary Lifting
def lifting_aufbauen(par):
    dep = tiefen(par)
    L = max(1, max(dep).bit_length())
    up0 = [p if p >= 0 else 0 for p in par]
    up = [up0]
    for _ in range(1, L):
        prev = up[-1]
        up.append([prev[x] for x in prev])
    return dep, up, L


def lifting_anfrage(S, u, v):
    dep, up, L = S
    if dep[u] < dep[v]:
        u, v = v, u
    diff, k = dep[u] - dep[v], 0
    while diff:
        if diff & 1:
            u = up[k][u]
        diff >>= 1
        k += 1
    if u == v:
        return u
    for k in range(L - 1, -1, -1):
        a, b = up[k][u], up[k][v]
        if a != b:
            u, v = a, b
    return up[0][u]


# ---------------------------------------------------------------- Euler-Tour des Baums + Sparse Table
def euler_aufbauen(par):
    n = len(par)
    dep = tiefen(par)
    kinder = [[] for _ in range(n)]
    for i in range(1, n):
        kinder[par[i]].append(i)
    first = [0] * n
    folge = [0]                                  # Schlüssel Tiefe · n + Knoten (Minimum = Knoten mit kleinster Tiefe)
    stapel = [(0, iter(kinder[0]))]
    while stapel:
        u, it = stapel[-1]
        v = next(it, -1)
        if v >= 0:
            first[v] = len(folge)
            folge.append(dep[v] * n + v)
            stapel.append((v, iter(kinder[v])))
        else:
            stapel.pop()
            if stapel:
                w = stapel[-1][0]
                folge.append(dep[w] * n + w)
    m = len(folge)
    tab = [folge]
    k = 1
    while (1 << k) <= m:
        prev, half = tab[-1], 1 << (k - 1)
        tab.append([a if a < b else b for a, b in zip(prev, prev[half:])])
        k += 1
    lg = [0] * (m + 2)
    for i in range(2, m + 2):
        lg[i] = lg[i >> 1] + 1
    return n, first, tab, lg


def euler_anfrage(S, u, v):
    n, first, tab, lg = S
    fu, fv = first[u], first[v]
    if fu > fv:
        fu, fv = fv, fu
    k = lg[fv - fu + 1]
    a = tab[k][fu]
    b = tab[k][fv - (1 << k) + 1]
    return (a if a < b else b) % n


VERFAHREN = {"naiv": (naiv_aufbauen, naiv_anfrage), "lifting": (lifting_aufbauen, lifting_anfrage), "euler": (euler_aufbauen, euler_anfrage)}
