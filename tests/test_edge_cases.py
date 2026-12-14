"""Randfälle: n = 1 und 2, Pfad, Stern, Gabel, u = v, Anfragen an die Wurzel, Extremwerte der Regler."""

import pytest

import lca_baeume as B
import lca_constants as C
import lca_evaluation as ev
import lca_kosten as K
import lca_verfahren as V
from lca_rng import SplitMix64
from referenz import brute_lca


def test_ein_knoten_alle_verfahren():
    par = [-1]
    h = K.Hilfsfelder(par)
    assert h.L == 1
    k = K.paar_kosten(h, [0], [0])
    assert (int(k["naiv"][0]), int(k["lifting"][0]), int(k["euler"][0]), int(k["lca"][0])) == (2, 2, 5, 0)
    for aufbauen, anfrage in ((V.naiv_aufbauen, V.naiv_anfrage), (V.lifting_aufbauen, V.lifting_anfrage), (V.euler_aufbauen, V.euler_anfrage)):
        z = V.Zaehler()
        S = aufbauen(par, z)
        z2 = V.Zaehler()
        assert anfrage(S, 0, 0, z2) == 0


def test_zwei_knoten_kosten():
    h = K.Hilfsfelder([-1, 0])
    k = K.paar_kosten(h, [0, 1, 1, 0], [0, 1, 0, 1])
    assert [int(x) for x in k["naiv"]] == [2, 2, 3, 3]
    assert [int(x) for x in k["lifting"]] == [2, 2, 3, 3]      # Tiefendifferenz 1: eine gesetzte Stelle, ein Vorfahr
    assert [int(x) for x in k["lca"]] == [0, 1, 0, 0]


def test_u_gleich_v_kostet_zwei_naiv_und_lifting_und_fuenf_euler():
    for form in ("Pfad", "gleichverteilt", "stern", "gabel"):
        par = B.erzeuge(form, 30, SplitMix64(2))
        h = K.Hilfsfelder(par)
        k = K.paar_kosten(h, list(range(30)), list(range(30)))
        assert set(int(x) for x in k["naiv"]) == {2} and set(int(x) for x in k["lifting"]) == {2} and set(int(x) for x in k["euler"]) == {5}


def test_wurzelanfragen_und_vorfahr_paare():
    par = B.erzeuge("gleichverteilt", 50, SplitMix64(8))
    h = K.Hilfsfelder(par)
    for v in range(50):
        k = K.paar_kosten(h, [0, v], [v, 0])
        assert [int(x) for x in k["lca"]] == [0, 0]
        assert int(k["naiv"][0]) == 2 + int(h.dep[v])                       # Wurzel: Abstand = Tiefe von v


def test_stern_und_gabel_lifting_stufen():
    stern = K.Hilfsfelder(B.stern(40))
    assert stern.L == 1                                                      # größte Tiefe 1: eine Stufe
    k = K.paar_kosten(stern, [1, 5], [2, 7])
    assert [int(x) for x in k["lifting"]] == [2 + 0 + 3, 2 + 0 + 3]          # gleiche Tiefe: 0 Einsen, kein Vorfahr: 2L + 1 = 3
    gabel = K.Hilfsfelder(B.gabel(40))
    assert gabel.L == 5                                                      # Tiefe bis 19: Bitlänge 5


@pytest.mark.parametrize("form", C.FORMEN)
@pytest.mark.parametrize("n", [C.N_OPTIONEN[0], C.N_OPTIONEN[1]])
def test_analyse_an_den_reglergrenzen_ohne_ausnahme(form, n):
    for q in (C.Q_OPTIONEN[0], C.Q_OPTIONEN[-1]):
        for zw in C.ZAEHLWEISEN:
            for baeume in (C.BAEUME_MIN, 3):
                s = ev.Settings(form, n, q, 0, 0, baeume, zw)
                a = ev.analyse(s)
                assert len(a["baeume"]) == baeume
                for fn in (ev.verdict_wann, ev.verdict_falle):
                    kind, text = fn(a)
                    assert kind in ("success", "info", "warning") and text
                assert ev.verdict_kernfrage_text(a) and ev.uebersicht_zeilen(a) and ev.falle_tabelle(a)


@pytest.mark.parametrize("form", C.FORMEN)
def test_abstandsexperiment_fuer_jede_form_bei_kleinem_n(form):
    zeilen = ev.abstand_zeilen(form, 100, 1, 1)
    d_max = C.ABSTAND_MAX_PFAD if form == "Pfad" else C.ABSTAND_MAX_ZUFALLSBAUM
    assert [z["d"] for z in zeilen] == list(range(1, d_max + 1))
    for z in zeilen:
        if z["naiv"] is not None:
            assert z["naiv"] == 2 + z["d"] and z["euler"] == 5.0 and z["naiv_ist_2_plus_d"] is True
            assert z["gefunden"] >= C.ABSTAND_MIN_WEGE
    assert ev.verdict_abstand(zeilen, form)[1]


def test_abstandsexperiment_ist_reproduzierbar():
    assert ev.abstand_zeilen("rekursiv", 300, 4, 4) == ev.abstand_zeilen("rekursiv", 300, 4, 4)


@pytest.mark.parametrize("form", C.FORMEN)
def test_zeit_tabellen_fuer_jede_form(form):
    assert len(ev.zeit_zeilen(form)) == 2 and ev.zeit_tabelle(form) and ev.zeit_schwellen_tabelle(form) and ev.verdict_zeit(form)[1]


def test_beispiel_antwortet_fuer_alle_paare_wie_die_definition():
    par = list(C.BEISPIEL_PAR)
    assert len(par) == len(C.BEISPIEL_NAMEN) == 11
    for u in range(11):
        for v in range(11):
            b = ev.beispiel(par, u, v)
            assert {d["antwort"] for d in b["verfahren"].values()} == {brute_lca(par, u, v)}
    assert ev.beispiel(par, 7, 5)["verfahren"]["lifting"]["kosten"] == 10 and ev.beispiel(par, 7, 5)["stufen"] == [21, 20, 18, 14, 6]


def test_pfad_mittel_stimmt_mit_der_summe_ueber_alle_paare_n_klein():
    for n in (2, 5, 12):
        h = K.Hilfsfelder(B.pfad(n))
        us = [u for u in range(n) for v in range(n)]
        vs = [v for u in range(n) for v in range(n)]
        mean = float(K.paar_kosten(h, us, vs)["naiv"].mean())
        assert mean == pytest.approx(ev.pfad_mittel_naiv(n))
