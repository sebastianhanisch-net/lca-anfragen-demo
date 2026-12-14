"""Kostenmodell `lca_kosten` (Formeln und schnelle numpy-Auswertung) gegen den zählenden Kern, die Referenz und die Definition."""

import numpy as np
import pytest

import lca_baeume as B
import lca_constants as C
import lca_kosten as K
import lca_verfahren as V
from lca_rng import SplitMix64
from referenz import CL, Euler, Lifting, Naiv, bfs_distance, brute_lca, counted, qcost

FORMEN = ["Pfad", "pfadnah", "gleichverteilt", "rekursiv", "sternnah", "Binärbaum", "8-när", "gabel", "stern"]


def test_sigma_handwerte():
    assert K.sigma(1) == 0          # m = 1: keine Stufe k >= 1
    assert K.sigma(11) == 20 + 18 + 14 + 6      # m = 21: Stufen 1..4 haben 20, 18, 14, 6 Einträge
    assert K.sigma(2) == 2          # m = 3: Stufe 1 hat 3 - 2 + 1 = 2 Einträge


def test_stufenzahl():
    assert [K.stufenzahl(h) for h in (0, 1, 2, 3, 4, 7, 8, 9999)] == [1, 1, 2, 2, 3, 3, 4, 14]


def test_vorberechnung_handwerte_h1():
    assert K.vorberechnung(11, 3, "alle Zugriffe") == {"naiv": 30, "lifting": 129, "euler": 466}
    assert K.vorberechnung(11, 3, "Faustregel") == {"naiv": 33, "lifting": 110, "euler": 261}


def test_faustregel_bei_n_10000():
    f = K.vorberechnung(10**4, 14, "Faustregel")
    assert f["euler"] == 821_701 and f["naiv"] == 30_000 and f["lifting"] == 3 * 10**4 * 14 + 10**4


def test_unbekannte_zaehlweise():
    with pytest.raises(ValueError):
        K.vorberechnung(5, 2, "Zeit")


@pytest.mark.parametrize("form", FORMEN)
@pytest.mark.parametrize("n", [1, 2, 3, 7, 20, 33, 100])
def test_vorberechnung_alle_und_schreibzugriffe_gleich_kern_und_referenz(form, n):
    par = B.erzeuge(form, n, SplitMix64(n))
    L = K.Hilfsfelder(par).L
    alle, schreiben = K.vorberechnung(n, L, "alle Zugriffe"), K.vorberechnung(n, L, "nur Schreibzugriffe")
    for name, kern, ref in (("naiv", V.naiv_aufbauen, Naiv), ("lifting", V.lifting_aufbauen, Lifting), ("euler", V.euler_aufbauen, Euler)):
        z = V.Zaehler()
        kern(par, z)
        _, r, w = counted(ref, CL(par))
        assert z.summe == r + w == alle[name], (form, n, name)
        assert z.schreiben == w == schreiben[name], (form, n, name)


@pytest.mark.parametrize("form", FORMEN)
@pytest.mark.parametrize("n", [1, 2, 5, 17, 40])
def test_anfragekosten_formeln_gleich_referenz_auf_allen_paaren(form, n):
    par = B.erzeuge(form, n, SplitMix64(n + 1))
    h = K.Hilfsfelder(par)
    us = [u for u in range(n) for v in range(n)]
    vs = [v for u in range(n) for v in range(n)]
    k = K.paar_kosten(h, us, vs)
    pc = CL(par)
    refs = {"naiv": Naiv(pc), "lifting": Lifting(pc), "euler": Euler(pc)}
    for i, (u, v) in enumerate(zip(us, vs)):
        assert int(k["lca"][i]) == brute_lca(par, u, v)
        assert int(k["abstand"][i]) == bfs_distance(par, u, v)      # Abstand durch Breitensuche
        for name, R in refs.items():
            assert int(k[name][i]) == qcost(R, u, v)[1], (form, n, u, v, name)


def test_einsen_vektor():
    x = np.arange(0, 70)
    assert [int(e) for e in K.einsen(x)] == [bin(int(i)).count("1") for i in x]


def test_lca_vektor_gegen_definition_gross():
    for form in ("gleichverteilt", "rekursiv", "pfadnah"):
        par = B.erzeuge(form, 500, SplitMix64(5))
        h = K.Hilfsfelder(par)
        rng = SplitMix64(1)
        us = [rng.below(500) for _ in range(300)]
        vs = [rng.below(500) for _ in range(300)]
        antworten = K.lca_vektor(h, us, vs)
        assert [int(x) for x in antworten] == [brute_lca(par, u, v) for u, v in zip(us, vs)]


def test_break_even_regeln():
    assert K.break_even(1000, 5, 30, 125) == pytest.approx(970 / 120)
    assert K.break_even(1000, 5, 30, 5) is None            # keine Ersparnis je Anfrage
    assert K.break_even(1000, 6, 30, 5) is None
    assert K.break_even(10, 4, 30, 5) == 0.0               # billiger und schneller von Anfang an
    # Gesamtkosten sind bei Q* gleich
    q = K.break_even(1000, 5, 30, 125)
    assert 1000 + q * 5 == pytest.approx(30 + q * 125)


def test_mittel_se():
    m, se = K.mittel_se([1, 2, 3, 4])
    assert m == 2.5 and se == pytest.approx((5 / 3) ** 0.5 / 2)
    assert K.mittel_se([7]) == (7.0, 0.0)


def test_baum_messung_ist_reproduzierbar_und_getrennte_seeds():
    a = K.baum_messung("gleichverteilt", 300, 35, 7, 2)
    b = K.baum_messung("gleichverteilt", 300, 35, 7, 2)
    assert a == b
    c = K.baum_messung("gleichverteilt", 300, 35, 8, 2)      # anderer Anfrage-Zufalls-Seed: derselbe Baum, andere Paare
    assert c["hoechste_tiefe"] == a["hoechste_tiefe"] and c["mean"]["naiv"] != a["mean"]["naiv"]
    d = K.baum_messung("gleichverteilt", 300, 36, 7, 2)      # anderer Baum-Zufalls-Seed
    assert d["hoechste_tiefe"] != a["hoechste_tiefe"] or d["mean"] != a["mean"]
    assert set(a["pre"]) == set(C.ZAEHLWEISEN) and a["mean"]["euler"] == 5.0
