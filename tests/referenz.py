"""Unabhängige Referenz für die Tests: die drei Verfahren (und Heavy-Light für den Absatz) mit einer zählenden Listenklasse neu geschrieben, dazu die Wahrheit aus der Definition.

Nichts hier importiert den Kern `lca_verfahren` oder das Kostenmodell. Zähleinheit wie in der Demo: Lesen oder Schreiben eines Eintrags in einem Hilfsfeld (die zählende Liste `CL`);
lokale Variablen, Laufzeitstapel und das Verzeichnis der Tabellenstufen zählen nicht. Dazu absichtlich fehlerhafte Fassungen (Fehlerfinder-Tests):
Lifting mit einer Stufe zu wenig, Euler ohne Tausch von u und v, naiv ohne Tiefenausgleich, Heavy-Light mit der Tiefe des Knotens statt des Kopfes."""

from __future__ import annotations

from collections import deque


class Z:
    r = 0
    w = 0


class CL(list):
    """Liste, die jedes Lesen und Schreiben eines Eintrags zählt."""

    def __getitem__(self, i):
        Z.r += 1
        return list.__getitem__(self, i)

    def __setitem__(self, i, v):
        Z.w += 1
        list.__setitem__(self, i, v)


def cl(n, fill=0):
    return CL([fill] * n)


def counted(f, *a, **k):
    """(Ergebnis, Lesezugriffe, Schreibzugriffe) eines Aufrufs."""
    Z.r = 0
    Z.w = 0
    res = f(*a, **k)
    return res, Z.r, Z.w


def qcost(m, u, v):
    """(Antwort, Zugriffe) einer Anfrage; Anfragen dürfen nicht schreiben."""
    Z.r = 0
    Z.w = 0
    res = m.query(u, v)
    assert Z.w == 0
    return res, Z.r


# ---------------------------------------------------------------- Verfahren
class Naiv:
    def __init__(self, par, ohne_ausgleich=False):
        n = len(par)
        self.par, self.dep, self.ohne = par, cl(n), ohne_ausgleich
        for i in range(1, n):
            self.dep[i] = self.dep[par[i]] + 1

    def query(self, u, v):
        par, dep = self.par, self.dep
        if self.ohne:                                     # fehlerhaft: gleichzeitig hochlaufen, ohne die Tiefen auszugleichen
            for _ in range(2 * len(par)):
                if u == v:
                    return u
                u, v = par[u] if par[u] >= 0 else u, par[v] if par[v] >= 0 else v
            return u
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


class Lifting:
    def __init__(self, par, levels_off_by=0):
        n = len(par)
        self.dep = cl(n)
        for i in range(1, n):
            self.dep[i] = self.dep[par[i]] + 1
        mx = 0
        for i in range(n):
            d = self.dep[i]
            if d > mx:
                mx = d
        self.L = max(1, mx.bit_length())
        up0 = cl(n)
        for i in range(n):
            p = par[i]
            up0[i] = p if p >= 0 else 0
        self.up = [up0]
        for k in range(1, self.L):
            prev, cur = self.up[-1], cl(n)
            for v in range(n):
                cur[v] = prev[prev[v]]
            self.up.append(cur)
        self.Lq = max(1, self.L - levels_off_by)          # nur für die absichtlich fehlerhafte Fassung

    def query(self, u, v):
        up, dep = self.up, self.dep
        du, dv = dep[u], dep[v]
        if du < dv:
            u, v, du, dv = v, u, dv, du
        diff, k = du - dv, 0
        while diff:
            if diff & 1:
                u = up[k][u]
            diff >>= 1
            k += 1
        if u == v:
            return u
        for k in range(self.Lq - 1, -1, -1):
            a, b = up[k][u], up[k][v]
            if a != b:
                u, v = a, b
        return up[0][u]


class Euler:
    def __init__(self, par, swap=True):
        n = len(par)
        self.n, self.swap = n, swap
        dep = cl(n)
        for i in range(1, n):
            dep[i] = dep[par[i]] + 1
        cnt = cl(n + 1)
        for i in range(1, n):
            p = par[i]
            cnt[p + 1] = cnt[p + 1] + 1
        for i in range(1, n + 1):
            cnt[i] = cnt[i] + cnt[i - 1]
        nxt = cl(n)
        for i in range(n):
            nxt[i] = cnt[i]
        flat = cl(max(1, n - 1))
        for i in range(1, n):
            p = par[i]
            k = nxt[p]
            flat[k] = i
            nxt[p] = k + 1
        m = 2 * n - 1
        euler, first = cl(m), cl(n)
        first[0] = 0
        euler[0] = dep[0] * n
        pos = 1
        su, si = [0], [cnt[0]]
        while su:
            u, i = su[-1], si[-1]
            if i < cnt[u + 1]:
                v = flat[i]
                si[-1] = i + 1
                first[v] = pos
                euler[pos] = dep[v] * n + v
                pos += 1
                su.append(v)
                si.append(cnt[v])
            else:
                su.pop()
                si.pop()
                if su:
                    w = su[-1]
                    euler[pos] = dep[w] * n + w
                    pos += 1
        self.tab = [euler]
        k = 1
        while (1 << k) <= m:
            prev, half, ln = self.tab[-1], 1 << (k - 1), m - (1 << k) + 1
            cur = cl(ln)
            for i in range(ln):
                a, b = prev[i], prev[i + half]
                cur[i] = a if a < b else b
            self.tab.append(cur)
            k += 1
        self.lg = cl(m + 2)
        for i in range(2, m + 2):
            self.lg[i] = self.lg[i >> 1] + 1
        self.first = first
        self.m = m

    def query(self, u, v):
        fu, fv = self.first[u], self.first[v]
        if self.swap and fu > fv:
            fu, fv = fv, fu
        k = self.lg[max(fv - fu + 1, 1)]
        a = self.tab[k][fu]
        b = self.tab[k][max(fu, fv - (1 << k) + 1)]
        return (a if a < b else b) % self.n


class HLD:
    """Heavy-Light-Zerlegung (nur für den Absatz der Demo; kein Verfahren der App)."""

    def __init__(self, par, depth_of_head=True):
        n = len(par)
        self.depth_of_head = depth_of_head
        dep = cl(n)
        for i in range(1, n):
            dep[i] = dep[par[i]] + 1
        size = cl(n)
        for i in range(n):
            size[i] = 1
        for i in range(n - 1, 0, -1):
            p = par[i]
            size[p] = size[p] + size[i]
        heavy = cl(n)
        for i in range(n):
            heavy[i] = -1
        for i in range(1, n):
            p = par[i]
            h = heavy[p]
            if h < 0:
                heavy[p] = i
            elif size[i] > size[h]:
                heavy[p] = i
        head = cl(n)
        head[0] = 0
        for i in range(1, n):
            p = par[i]
            if heavy[p] == i:
                head[i] = head[p]
            else:
                head[i] = i
        self.par, self.dep, self.size, self.heavy, self.head = par, dep, size, heavy, head

    def query(self, u, v):
        head, dep, par = self.head, self.dep, self.par
        hu, hv = head[u], head[v]
        cap = 4 * len(par) + 10
        while hu != hv and cap > 0:
            cap -= 1
            if (dep[hu] > dep[hv]) if self.depth_of_head else (dep[u] > dep[v]):
                u = par[hu]
                hu = head[u]
            else:
                v = par[hv]
                hv = head[v]
        return u if dep[u] < dep[v] else v


# ---------------------------------------------------------------- Wahrheit aus der Definition
def anc_path(par, x):
    """Wurzelweg von x: x, Elternknoten, … bis zur Wurzel."""
    out = []
    while x >= 0:
        out.append(x)
        x = par[x]
    return out


def brute_lca(par, u, v):
    """Tiefster gemeinsamer Vorfahr als Schnitt der Wurzelwege (Definition)."""
    a = set(anc_path(par, u))
    for x in anc_path(par, v):
        if x in a:
            return x
    raise AssertionError


def depth_of(par, x):
    return len(anc_path(par, x)) - 1


def adjacency(par):
    adj = [[] for _ in par]
    for i in range(1, len(par)):
        adj[i].append(par[i])
        adj[par[i]].append(i)
    return adj


def bfs_distance(par, u, v):
    """Zahl der Kanten des Wegs von u nach v per Breitensuche (ohne die Elternfeld-Logik der Verfahren)."""
    adj = adjacency(par)
    dist = {u: 0}
    dq = deque([u])
    while dq:
        x = dq.popleft()
        for y in adj[x]:
            if y not in dist:
                dist[y] = dist[x] + 1
                dq.append(y)
    return dist[v]


def leichte_kanten_je_wurzelweg(par):
    """Größtes Maß leichter Kanten (Kanten zum nicht schwersten Kind) auf einem Wurzelweg; Teilbaumgrößen durch Zählen, Gleichstand: kleinster Index."""
    n = len(par)
    size = [sum(1 for y in range(n) if x in anc_path(par, y)) for x in range(n)]
    heavy = [-1] * n
    for p in range(n):
        kids = [i for i in range(1, n) if par[i] == p]
        if kids:
            heavy[p] = min(kids, key=lambda c: (-size[c], c))
    best = 0
    for x in range(n):
        k, y = 0, x
        while par[y] >= 0:
            if heavy[par[y]] != y:
                k += 1
            y = par[y]
        best = max(best, k)
    return best
