"""Bäume erzeugen: Elternfeld in Breitenordnung (par[i] < i, par[0] = -1, Wurzel 0, Knoten 0 = oberste Stelle), Zählweise der Zufallsbäume, Zufallswege.

Zufall nur über einen übergebenen SplitMix64 (`lca_rng`). Zählweise der Zufallsbäume (in jeder Aussage mitnennen):
  gleichverteilt = unter allen n^(n-2) beschrifteten Bäumen gleichverteilt (Prüfer-Folge), danach von Knoten 0 aus in Breitenordnung umnummeriert,
  rekursiv       = Knoten i hängt an einem unter 0..i-1 gleichverteilt gezogenen Vater,
  pfadnah        = Vater i-1 mit Wahrscheinlichkeit 0,9, sonst gleichverteilt unter 0..i-1,
  sternnah       = Vater 0 mit Wahrscheinlichkeit 0,9, sonst gleichverteilt unter 0..i-1 (einschließlich 0),
  Binärbaum      = Vater (i - 1) // 2, 8-när = Vater (i - 1) // 8, Pfad = Vater i - 1 (feste Formen)."""

from __future__ import annotations

import lca_constants as C
import lca_pruefer

P_NAH = 0.9  # Wahrscheinlichkeit des bevorzugten Vaters bei „pfadnah“ und „sternnah“


def breiten_eltern(n: int, kanten) -> list[int]:
    """Elternfeld in Breitenordnung ab Knoten 0: Knoten werden in der Reihenfolge ihrer Entdeckung neu nummeriert (Eltern vor Kindern)."""
    adj: list[list[int]] = [[] for _ in range(n)]
    for a, b in kanten:
        adj[a].append(b)
        adj[b].append(a)
    neu = {0: 0}
    order = [0]
    par = [-1] * n
    for u in order:
        for v in adj[u]:
            if v not in neu:
                neu[v] = len(order)
                par[neu[v]] = neu[u]
                order.append(v)
    if len(order) != n:
        raise ValueError("kein zusammenhängender Baum")
    return par


def gleichverteilt(n: int, rng) -> list[int]:
    if n == 1:
        return [-1]
    if n == 2:
        return [-1, 0]
    return breiten_eltern(n, lca_pruefer.decode([rng.below(n) for _ in range(n - 2)], n))


def rekursiv(n: int, rng) -> list[int]:
    return [-1] + [rng.below(i) for i in range(1, n)]


def pfadnah(n: int, rng) -> list[int]:
    return [-1] + [i - 1 if rng.random() < P_NAH else rng.below(i) for i in range(1, n)]


def sternnah(n: int, rng) -> list[int]:
    return [-1] + [0 if rng.random() < P_NAH else rng.below(i) for i in range(1, n)]


def pfad(n: int, rng=None) -> list[int]:
    return [-1] + [i - 1 for i in range(1, n)]


def binaer(n: int, rng=None) -> list[int]:
    return [-1] + [(i - 1) // 2 for i in range(1, n)]


def breit(n: int, rng=None) -> list[int]:
    return [-1] + [(i - 1) // 8 for i in range(1, n)]


def gabel(n: int, rng=None) -> list[int]:
    """Wurzel mit zwei langen Pfaden (nur für Tests): Knoten 1 und 2 an der Wurzel, danach jeder Knoten am vorletzten."""
    return [-1] + [0 if i <= 2 else i - 2 for i in range(1, n)]


def stern(n: int, rng=None) -> list[int]:
    """Alle Knoten an der Wurzel (nur für Tests)."""
    return [-1] + [0] * (n - 1)


ERZEUGER = {"pfad": pfad, "pfadnah": pfadnah, "gleichverteilt": gleichverteilt, "rekursiv": rekursiv, "sternnah": sternnah, "binaer": binaer, "breit": breit,
            "gabel": gabel, "stern": stern}


def erzeuge(form: str, n: int, rng) -> list[int]:
    """Elternfeld der Form `form` (Anzeigename aus `lca_constants.FORMEN` oder Schlüssel von ERZEUGER) mit n Knoten."""
    if n < 1:
        raise ValueError("n muss mindestens 1 sein")
    return ERZEUGER[C.FORM_SCHLUESSEL.get(form, form)](n, rng)


def kinder(par) -> list[list[int]]:
    ch: list[list[int]] = [[] for _ in range(len(par))]
    for i in range(1, len(par)):
        ch[par[i]].append(i)
    return ch


def kanten(par) -> list[tuple[int, int]]:
    return [(par[i], i) for i in range(1, len(par))]


def adjazenz(par) -> list[list[int]]:
    adj: list[list[int]] = [[] for _ in range(len(par))]
    for i in range(1, len(par)):
        adj[i].append(par[i])
        adj[par[i]].append(i)
    return adj


def tiefen(par) -> list[int]:
    d = [0] * len(par)
    for i in range(1, len(par)):
        d[i] = d[par[i]] + 1
    return d


def zufallsweg(adj, start: int, laenge: int, rng):
    """Zufallsweg ohne Umkehr von `laenge` Kanten ab `start`; Endknoten oder None, wenn er in einem Blatt endet.

    In einem Baum ist der Weg ohne Umkehr ein Pfad, Anfang und Ende haben also genau den Abstand `laenge`."""
    vorher, u = -1, start
    for _ in range(laenge):
        moegliche = [w for w in adj[u] if w != vorher]
        if not moegliche:
            return None
        vorher, u = u, moegliche[rng.below(len(moegliche))]
    return u


def wegpaare(par, laenge: int, anzahl: int, versuche: int, rng):
    """Bis zu `anzahl` Paare (Start, Ende) im Abstand `laenge`: Startknoten gleichverteilt, Wege, die in einem Blatt enden, werden verworfen.

    Verzerrung (benannt): Startknoten, von denen aus lange Wege möglich sind, werden häufiger genommen. Liefert (Paare, Zahl der Versuche)."""
    adj = adjazenz(par)
    n = len(par)
    paare = []
    gemacht = 0
    while len(paare) < anzahl and gemacht < versuche:
        gemacht += 1
        s = rng.below(n)
        e = zufallsweg(adj, s, laenge, rng)
        if e is not None:
            paare.append((s, e))
    return paare, gemacht
