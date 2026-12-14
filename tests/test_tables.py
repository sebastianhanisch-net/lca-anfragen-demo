"""Eingefrorene Tabellen `lca_tables.json`: Aufbau, Ordnung der Zeiten und Neu-Rechnen der deterministischen Teile (Zugriffe, Schwellen).

Zeiten werden nie als feste Zahl geprüft, nur als Ordnung (Minimum ≤ Median ≤ Maximum, größer als 0). Die deterministischen Teile (Band über 30 Bäume, Q* nach Zugriffen der Wanduhr-Zellen)
werden aus den Zufalls-Seeds neu gerechnet, bis auf eine relative Toleranz von 1e-9 (andere numpy-Version, andere Plattform)."""

import importlib.util
import json
from pathlib import Path

import pytest

import lca_constants as C

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("lca_make_tables", ROOT / "tools" / "lca_make_tables.py")
T = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T)
DATEN = json.loads((ROOT / "lca_tables.json").read_text(encoding="utf-8"))


def test_aufbau_band():
    zeilen = DATEN["band"]["zeilen"]
    assert [(z["form"], z["n"]) for z in zeilen] == [(f, n) for n in (10**4, 10**5) for f in C.FORMEN]
    for z in zeilen:
        assert z["baeume"] == 30 and z["paare"] == C.PAARE and len(z["naiv_mittel"]) == 30
        for schluessel in ("q_euler_alle", "q_lifting_alle", "q_euler_faust", "q_euler_schreiben"):
            q = z[schluessel]
            assert q["nie"] in (0, 30)                      # Formen mit Schwelle haben sie in jedem Baum, die anderen in keinem
            if q["verteilung"] is not None:
                lo, p5, med, p95, hi = q["verteilung"]
                assert lo <= p5 <= med <= p95 <= hi


def test_aufbau_zeit():
    zeilen = DATEN["zeit"]["zeilen"]
    assert [(z["form"], z["n"]) for z in zeilen] == [(f, n) for n in (10**4, 10**5) for f in C.FORMEN]
    for z in zeilen:
        assert (z["baeume"], z["paare"], z["wiederholungen"]) == ((5, 1000, 7) if z["n"] == 10**4 else (3, 300, 5))
        for v in C.VERFAHREN:
            lo, mid, hi = z[v]["pre_s"]
            lo2, mid2, hi2 = z[v]["q_us"]
            assert 0 < lo <= mid <= hi and 0 < lo2 <= mid2 <= hi2
        # Ordnung der Vorberechnung in Sekunden: naiv < Lifting < Euler (robust, Faktoren von 4 und mehr)
        assert z["naiv"]["pre_s"][1] < z["lifting"]["pre_s"][1] < z["euler"]["pre_s"][1]


def test_band_neu_gerechnet_n_10000_alle_formen():
    for z in DATEN["band"]["zeilen"]:
        if z["n"] == 10**4:
            assert T.gleich(T.zelle_band(z["form"], z["n"]), z), z["form"]


@pytest.mark.parametrize("form", ["Pfad", "8-när", "sternnah"])
def test_band_neu_gerechnet_n_100000_schnelle_formen(form):
    z = next(z for z in DATEN["band"]["zeilen"] if z["n"] == 10**5 and z["form"] == form)
    assert T.gleich(T.zelle_band(form, 10**5), z)


def test_q_nach_zugriffen_der_wanduhr_zellen_neu_gerechnet():
    for z in DATEN["zeit"]["zeilen"]:
        assert T.gleich(T.zelle_zugriffe_zeit(z), z["q_zugriffe"]), (z["form"], z["n"])


def test_gleich_vergleicht_mit_toleranz():
    assert T.gleich({"a": [1.0, 2.0]}, {"a": [1.0 + 1e-12, 2.0]}) and not T.gleich({"a": [1.0]}, {"a": [1.1]})
    assert not T.gleich({"a": 1}, {"b": 1}) and T.gleich(None, None) and not T.gleich(None, 1.0)


def test_check_laeuft_ohne_abweichung_auf_dem_zeit_abschnitt_struktur():
    assert T.check(["zeit"]) == 0


def test_prognose_zaehlung_stimmt_mit_der_tabelle():
    lo, hi = DATEN["zeit"]["prognose_band"]
    stimmt = [T.prognose_stimmt(z) for z in DATEN["zeit"]["zeilen"]]
    assert (lo, hi) == (0.5, 2.0) and sum(stimmt) == 10 and len(stimmt) == 14
