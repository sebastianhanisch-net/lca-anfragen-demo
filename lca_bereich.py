"""Brücke: Bereichsminimum und Kartesischer Baum (kleine Felder, live).

Der Kartesische Baum eines Feldes (Minimum an der Wurzel, Reihenfolge der Positionen von links nach rechts) hat die Eigenschaft: LCA(i, j) = Position des Minimums von a[i..j].
Hier wird sie für alle Bereiche eines Feldes mit dem Kern (Euler-Tour des Baums + Sparse Table) gegen die Aufzählung des Minimums geprüft."""

from __future__ import annotations

import lca_verfahren as V
from lca_rng import SplitMix64


def feld_wuerfeln(n: int, seed: int) -> list[int]:
    """Eine Permutation von 1..n (alle Werte verschieden), Fisher-Yates mit SplitMix64."""
    a = list(range(1, n + 1))
    SplitMix64(seed).shuffle(a)
    return a


def kartesischer_baum(a) -> list[int]:
    """Elternfeld über den Positionen (-1 an der Wurzel) des Kartesischen Baums mit Minimum an der Wurzel (Stapelverfahren, linear)."""
    par = [-1] * len(a)
    stapel: list[int] = []
    for i, x in enumerate(a):
        letzter = -1
        while stapel and a[stapel[-1]] > x:
            letzter = stapel.pop()
        if letzter >= 0:
            par[letzter] = i
        if stapel:
            par[i] = stapel[-1]
        stapel.append(i)
    return par


def in_breitenordnung(par_pos):
    """Dasselbe Elternfeld mit Knoten in Breitenordnung (Eltern vor Kindern, wie der Kern es verlangt): (Elternfeld, nummer), nummer[Position] = neuer Name."""
    n = len(par_pos)
    kinder: list[list[int]] = [[] for _ in range(n)]
    wurzel = 0
    for i, p in enumerate(par_pos):
        if p < 0:
            wurzel = i
        else:
            kinder[p].append(i)
    ordnung = [wurzel]
    for u in ordnung:
        ordnung += kinder[u]
    nummer = [0] * n
    for neu, pos in enumerate(ordnung):
        nummer[pos] = neu
    par = [-1] * n
    for pos in ordnung[1:]:
        par[nummer[pos]] = nummer[par_pos[pos]]
    return par, nummer


def bereichs_pruefung(a) -> dict:
    """Alle Bereiche i <= j: LCA(i, j) im Kartesischen Baum (Kern, Euler + Sparse Table) gegen die Position des Minimums von a[i..j] (Aufzählung).

    Rückgabe: Zahl der Bereiche, Zahl der übereinstimmenden, Elternfeld über den Positionen."""
    n = len(a)
    par_pos = kartesischer_baum(a)
    par, nummer = in_breitenordnung(par_pos)
    S = V.euler_aufbauen(par, V.Zaehler())
    pos_von = [0] * n
    for pos, neu in enumerate(nummer):
        pos_von[neu] = pos
    z = V.Zaehler()
    stimmt = gesamt = 0
    for i in range(n):
        for j in range(i, n):
            lca_pos = pos_von[V.euler_anfrage(S, nummer[i], nummer[j], z)]
            minimum = min(range(i, j + 1), key=lambda t: a[t])
            gesamt += 1
            stimmt += lca_pos == minimum
    return {"gesamt": gesamt, "stimmt": stimmt, "par_pos": par_pos}


def lca_im_baum(a, i: int, j: int) -> tuple[int, int]:
    """(LCA-Position des Kartesischen Baums, Position des Minimums von a[i..j]) für einen Bereich i <= j."""
    par, nummer = in_breitenordnung(kartesischer_baum(a))
    S = V.euler_aufbauen(par, V.Zaehler())
    pos_von = {neu: pos for pos, neu in enumerate(nummer)}
    lca = pos_von[V.euler_anfrage(S, nummer[i], nummer[j], V.Zaehler())]
    return lca, min(range(i, j + 1), key=lambda t: a[t])
