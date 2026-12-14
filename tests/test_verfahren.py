"""Der zählende Kern `lca_verfahren` gegen die Handrechnung am 11-Knoten-Baum, gegen die unabhängige Referenz (zählende Listenklasse) und gegen Fehlerfinder."""

import pytest

import lca_baeume as B
import lca_verfahren as V
from lca_rng import SplitMix64
from referenz import CL, HLD, Euler, Lifting, Naiv, brute_lca, counted, depth_of, qcost

FORMEN = ["Pfad", "pfadnah", "gleichverteilt", "rekursiv", "sternnah", "Binärbaum", "8-när", "gabel", "stern"]
HAND_ANFRAGEN = [  # (u, v, LCA, naiv, Lifting, Euler): von Hand gerechnet (Zugriffe der Anfrage)
    (7, 5, 1, 5, 10, 5),
    (10, 9, 6, 5, 10, 5),
    (7, 10, 0, 9, 10, 5),
    (7, 4, 4, 3, 3, 5),
    (9, 9, 9, 2, 2, 5),
    (2, 10, 0, 7, 11, 5),
]


def _zaehler():
    return V.Zaehler()


def test_zaehler_summe_ist_lesen_plus_schreiben():
    z = _zaehler()
    z.lesen, z.schreiben = 3, 4
    assert z.summe == 7


def test_tiefen_h1(h1):
    z = _zaehler()
    assert V.tiefen_zaehlen(h1, z) == [0, 1, 1, 1, 2, 2, 2, 3, 3, 3, 4] == [depth_of(h1, x) for x in range(11)]
    assert z.summe == 3 * (11 - 1)


def test_vorberechnung_h1_von_hand(h1):
    for aufbauen, erwartet in ((V.naiv_aufbauen, 30), (V.lifting_aufbauen, 129), (V.euler_aufbauen, 466)):
        z = _zaehler()
        aufbauen(h1, z)
        assert z.summe == erwartet


def test_euler_folge_h1_von_hand(h1):
    tour = [0, 1, 4, 7, 4, 1, 5, 1, 0, 2, 0, 3, 6, 8, 10, 8, 6, 9, 6, 3, 0]
    first = {0: 0, 1: 1, 2: 9, 3: 11, 4: 2, 5: 6, 6: 12, 7: 3, 8: 13, 9: 17, 10: 14}
    S = V.euler_aufbauen(h1, _zaehler())
    assert [k % 11 for k in S["tab"][0]] == tour
    assert list(S["first"]) == [first[x] for x in range(11)]
    assert [len(t) for t in S["tab"]] == [21, 20, 18, 14, 6]      # Stufen k = 0..4, zusammen 79 Einträge
    assert sum(len(t) for t in S["tab"]) == 79


def test_lifting_tabelle_h1_von_hand(h1):
    S = V.lifting_aufbauen(h1, _zaehler())
    assert S["L"] == 3
    assert list(S["up"][0]) == [0, 0, 0, 0, 1, 1, 3, 4, 6, 6, 8]
    assert list(S["up"][1]) == [0, 0, 0, 0, 0, 0, 0, 1, 3, 3, 6]
    assert list(S["up"][2]) == [0] * 11


@pytest.mark.parametrize("u,v,lca,c_naiv,c_lift,c_euler", HAND_ANFRAGEN)
def test_handanfragen_h1(h1, u, v, lca, c_naiv, c_lift, c_euler):
    Sn = V.naiv_aufbauen(h1, _zaehler())
    Sl = V.lifting_aufbauen(h1, _zaehler())
    Se = V.euler_aufbauen(h1, _zaehler())
    for f, S, c in ((V.naiv_anfrage, Sn, c_naiv), (V.lifting_anfrage, Sl, c_lift), (V.euler_anfrage, Se, c_euler)):
        z = _zaehler()
        assert f(S, u, v, z) == lca
        assert z.summe == c and z.schreiben == 0


def test_summen_der_sechs_handanfragen():
    assert [sum(r[i] for r in HAND_ANFRAGEN) for i in (3, 4, 5)] == [31, 46, 30]


def test_heavy_light_h1_von_hand(h1):
    """Zusatz für den Absatz (Referenzklasse): sechs Handanfragen kosten insgesamt 40, Vorberechnung 164 (16n − 13 + U mit U = 1)."""
    pc = CL(h1)
    h, r, w = counted(HLD, pc)
    assert r + w == 164 == 16 * 11 - 13 + 1
    assert sum(qcost(h, u, v)[1] for u, v, *_ in HAND_ANFRAGEN) == 40


@pytest.mark.parametrize("form", FORMEN)
@pytest.mark.parametrize("n", [1, 2, 3, 8, 21, 40])
def test_kern_gleich_referenz_vorberechnung_und_alle_paare(form, n):
    """Antworten (gegen die Definition: Schnitt der Wurzelwege) und Zugriffe jeder Anfrage: Kern gegen unabhängige Referenz, alle Paare."""
    par = B.erzeuge(form, n, SplitMix64(n + 3))
    Sn, Sl, Se = V.naiv_aufbauen(par, _zaehler()), V.lifting_aufbauen(par, _zaehler()), V.euler_aufbauen(par, _zaehler())
    pc = CL(par)
    Rn, Rl, Re = Naiv(pc), Lifting(pc), Euler(pc)
    for u in range(n):
        for v in range(n):
            wahr = brute_lca(par, u, v)
            for f, S, R in ((V.naiv_anfrage, Sn, Rn), (V.lifting_anfrage, Sl, Rl), (V.euler_anfrage, Se, Re)):
                z = _zaehler()
                antwort = f(S, u, v, z)
                r_antwort, r_kosten = qcost(R, u, v)
                assert antwort == wahr == r_antwort, (form, n, u, v)
                assert z.summe == r_kosten, (form, n, u, v)


@pytest.mark.parametrize("form", FORMEN)
@pytest.mark.parametrize("n", [1, 2, 5, 19, 64, 200])
def test_vorberechnung_kern_gleich_referenz_lesen_und_schreiben(form, n):
    par = B.erzeuge(form, n, SplitMix64(n))
    for kern, ref in ((V.naiv_aufbauen, Naiv), (V.lifting_aufbauen, Lifting), (V.euler_aufbauen, Euler)):
        z = _zaehler()
        kern(par, z)
        _, r, w = counted(ref, CL(par))
        assert (z.lesen, z.schreiben) == (r, w), (form, n, ref.__name__)


def test_fehlerfinder_lifting_mit_einer_stufe_zu_wenig_wird_gefunden():
    """Die Test-Referenz muss einen absichtlich falschen Lifting-Aufbau erkennen: die Antworten weichen im Pfad bei großem Abstand ab."""
    par = B.pfad(40, None)
    gut, schlecht = Lifting(CL(par)), Lifting(CL(par), levels_off_by=1)
    falsch = sum(1 for u in range(40) for v in range(40) if qcost(gut, u, v)[0] != qcost(schlecht, u, v)[0])
    # Wurzelweg-Lifting im Pfad: u und v gleich tief nur für u = v, dann u == v ist trivial: der Fehler zeigt sich erst in Bäumen mit gleich tiefen verschiedenen Knoten
    par2 = B.binaer(63, None)
    gut2, schlecht2 = Lifting(CL(par2)), Lifting(CL(par2), levels_off_by=1)
    falsch2 = sum(1 for u in range(63) for v in range(63) if qcost(gut2, u, v)[0] != qcost(schlecht2, u, v)[0])
    assert falsch == 0 and falsch2 > 0


def test_fehlerfinder_euler_ohne_tausch_und_naiv_ohne_ausgleich_werden_gefunden():
    par = B.binaer(63, None)
    paare = [(u, v) for u in range(63) for v in range(63)]
    e_ohne = Euler(CL(par), swap=False)
    assert any(brute_lca(par, u, v) != qcost(e_ohne, u, v)[0] for u, v in paare)
    n_ohne = Naiv(CL(par), ohne_ausgleich=True)
    assert any(brute_lca(par, u, v) != qcost(n_ohne, u, v)[0] for u, v in paare)
    h_falsch = HLD(CL(par), depth_of_head=False)
    h_gut = HLD(CL(par))
    assert all(brute_lca(par, u, v) == qcost(h_gut, u, v)[0] for u, v in paare)
    assert any(brute_lca(par, u, v) != qcost(h_falsch, u, v)[0] for u, v in paare)


def test_kern_lifting_mit_zu_wenigen_stufen_wird_vom_kern_selbst_gefunden():
    """Der Kern hat denselben Fehlerschalter (`stufen=`): mit einer Stufe zu wenig stimmt die Antwort in einem Binärbaum nicht für alle Paare."""
    par = B.binaer(63, None)
    S = V.lifting_aufbauen(par, _zaehler())
    falsch = sum(1 for u in range(63) for v in range(63) if V.lifting_anfrage(S, u, v, _zaehler(), stufen=S["L"] - 1) != brute_lca(par, u, v))
    assert falsch > 0
    assert all(V.lifting_anfrage(S, u, v, _zaehler()) == brute_lca(par, u, v) for u in range(63) for v in range(63))


def test_euler_kern_ohne_tauschen_wird_vom_kern_selbst_gefunden():
    par = B.binaer(63, None)
    S = V.euler_aufbauen(par, _zaehler())
    assert any(V.euler_anfrage(S, u, v, _zaehler(), tauschen=False) != brute_lca(par, u, v) for u in range(63) for v in range(63))
