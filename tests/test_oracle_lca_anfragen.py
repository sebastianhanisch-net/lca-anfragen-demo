"""Orakel-Test lca-anfragen-demo / lca_anfragen: LCA-Antworten und Zugriffskosten gegen eine andere Rechenweise.

Orakel 1: der tiefste gemeinsame Vorfahr aus der Definition (Schnitt der beiden Wurzelwege, `referenz.brute_lca`), dazu
Orakel 2: networkx (`networkx.lowest_common_ancestor`, ein gerichteter Baum mit Kanten Eltern -> Kind), eine zweite, fremde Implementierung.
Orakel 3 für die Kosten: Abstand durch Breitensuche (`bfs_distance`) für naiv = 2 + Abstand, und die zählende Listenklasse der Referenz.
Handbeispiel (11 Stellen, `conftest.h1`) vorab von Hand gerechnet; Fehlerfinder in `test_verfahren.py` zeigen, dass diese Orakel falsche Fassungen erkennen.
Die Kosten der Euler-Tour (5) und die Vorberechnungsformeln sind in `test_kosten.py` gegen den Kern und die Referenz geprüft."""

import pytest

import lca_baeume as B
import lca_kosten as K
import lca_verfahren as V
from lca_rng import SplitMix64
from referenz import bfs_distance, brute_lca

FORMEN = ["Pfad", "pfadnah", "gleichverteilt", "rekursiv", "sternnah", "Binärbaum", "8-när", "gabel", "stern"]


def test_kern_antworten_gegen_networkx_und_definition_auf_kleinen_baeumen():
    nx = pytest.importorskip("networkx")
    for form in FORMEN:
        for n in (1, 2, 3, 6, 15, 30):
            par = B.erzeuge(form, n, SplitMix64(n * 7))
            g = nx.DiGraph()
            g.add_nodes_from(range(n))
            g.add_edges_from((par[i], i) for i in range(1, n))
            Sn, Sl, Se = V.naiv_aufbauen(par, V.Zaehler()), V.lifting_aufbauen(par, V.Zaehler()), V.euler_aufbauen(par, V.Zaehler())
            h = K.Hilfsfelder(par)
            for u in range(n):
                for v in range(n):
                    erwartet = nx.lowest_common_ancestor(g, u, v)
                    assert erwartet == brute_lca(par, u, v), (form, n, u, v)      # die beiden Orakel stimmen untereinander
                    assert V.naiv_anfrage(Sn, u, v, V.Zaehler()) == erwartet
                    assert V.lifting_anfrage(Sl, u, v, V.Zaehler()) == erwartet
                    assert V.euler_anfrage(Se, u, v, V.Zaehler()) == erwartet
                    assert int(K.lca_vektor(h, [u], [v])[0]) == erwartet


def test_networkx_antwortet_auf_dem_handbeispiel_wie_von_hand(h1):
    nx = pytest.importorskip("networkx")
    g = nx.DiGraph([(h1[i], i) for i in range(1, 11)])
    assert [nx.lowest_common_ancestor(g, u, v) for u, v in ((7, 5), (10, 9), (7, 10), (7, 4), (9, 9), (2, 10))] == [1, 6, 0, 4, 9, 0]


def test_naive_kosten_sind_zwei_plus_abstand_aus_der_breitensuche():
    for form in FORMEN:
        par = B.erzeuge(form, 25, SplitMix64(3))
        h = K.Hilfsfelder(par)
        for u in range(25):
            for v in range(25):
                k = K.paar_kosten(h, [u], [v])
                assert int(k["naiv"][0]) == 2 + bfs_distance(par, u, v)


def test_mittel_im_pfad_ist_die_geschlossene_formel():
    """Pfad: Mittel der naiven Kosten über alle n² geordneten Paare ist 2 + (n² − 1) / (3n) (Orakel: geschlossene Formel, exakt in Brüchen)."""
    from fractions import Fraction

    for n in (1, 2, 3, 10, 57):
        h = K.Hilfsfelder(B.pfad(n))
        us = [u for u in range(n) for v in range(n)]
        vs = [v for u in range(n) for v in range(n)]
        summe = int(K.paar_kosten(h, us, vs)["naiv"].sum())
        assert Fraction(summe, n * n) == 2 + Fraction(n * n - 1, 3 * n)


def test_randfaelle_ein_und_zwei_knoten():
    for n in (1, 2):
        par = B.pfad(n)
        S = V.euler_aufbauen(par, V.Zaehler())
        for u in range(n):
            for v in range(n):
                assert V.euler_anfrage(S, u, v, V.Zaehler()) == min(u, v)       # in der Kette 0 - 1 ist die LCA der kleinere Knoten
