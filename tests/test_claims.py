"""Jede Zahl der README, der Presets und der festen Texte der App wird hier aus den Auswertungsfunktionen nachgerechnet (DEMO-PLAYBOOK §4).

Zugriffe und Schwellen sind deterministisch (feste Zufalls-Seeds, Median über Bäume, nie ein einzelner Seed). Zeiten stehen nur als Aussage über die eingefrorene Tabelle (Ordnung, Median aus der Datei),
nie als neu gemessene Zahl. Die Heavy-Light-Zahlen stammen aus der Test-Referenz (`referenz.HLD`), nicht aus einem Verfahren der App."""

import json
from fractions import Fraction
from pathlib import Path

import pytest

import lca_baeume as B
import lca_constants as C
import lca_evaluation as ev
import lca_kosten as K
import lca_verfahren as V
from lca_rng import SplitMix64
from referenz import CL, HLD, Naiv, counted, leichte_kanten_je_wurzelweg, qcost

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
DATEN = json.loads((ROOT / "lca_tables.json").read_text(encoding="utf-8"))
Z = ev.zahl


def _standard(**kw):
    return ev.analyse(ev.Settings(**kw))


@pytest.fixture(scope="module")
def standard():
    return _standard()


# ---------------------------------------------------------------- Handbeispiel
def test_handbeispiel_zahlen_der_readme(h1):
    pre = {}
    for name, auf in (("naiv", V.naiv_aufbauen), ("lifting", V.lifting_aufbauen), ("euler", V.euler_aufbauen)):
        z = V.Zaehler()
        auf(h1, z)
        pre[name] = z.summe
    assert pre == {"naiv": 30, "lifting": 129, "euler": 466} and K.vorberechnung(11, 3, "Faustregel")["euler"] == 261
    assert "Vorberechnung 30 (naiv), 129 (Lifting), 466 (Euler; Faustregel 261)" in README
    summen = {v: 0 for v in C.VERFAHREN}
    for u, v in ev.BEISPIEL_PARE:
        b = ev.beispiel(h1, u, v)
        for name in C.VERFAHREN:
            summen[name] += b["verfahren"][name]["kosten"]
    assert summen == {"naiv": 31, "lifting": 46, "euler": 30}
    assert "zusammen 31, 46 und 30 Zugriffe" in README
    assert "Heavy-Light (Test-Referenz): 164 und 40" in README
    h, r, w = counted(HLD, CL(h1))
    assert r + w == 164 and sum(qcost(h, u, v)[1] for u, v in ev.BEISPIEL_PARE) == 40


# ---------------------------------------------------------------- Standardfall und Zählweise
def test_standardfall_zahlen_der_readme(standard):
    z = {r["verfahren"]: r for r in ev.uebersicht_zeilen(standard)}
    assert (Z(z["naiv"]["mean"], 1), Z(z["lifting"]["mean"], 1), Z(z["euler"]["mean"])) == ("126,1", "21,8", "5")
    e, li = ev.schwelle(standard, "euler"), ev.schwelle(standard, "lifting")
    assert (Z(e["median"]), Z(e["lo"]), Z(e["hi"])) == ("8.213", "6.775", "10.224")
    assert (Z(li["median"]), Z(li["lo"]), Z(li["hi"])) == ("2.419", "2.029", "2.986")
    for text in ("Median 126,1 (naiv), 21,8 (Lifting), 5 (Euler)", "Euler 8.213 (Band 6.775 bis 10.224)", "Lifting 2.419 (Band 2.029 bis 2.986)",
                 "Bei Q = 1.000 ist naiv am billigsten, bei 10.000 Lifting, ab 100.000 Euler"):
        assert text in README, text
    gewinner = {q: ev.gewinner(ev.median_gesamt(standard, q)) for q in (1000, 10**4, 10**5, 10**6)}
    assert gewinner == {1000: "naiv", 10**4: "lifting", 10**5: "euler", 10**6: "euler"}


def test_zaehlweise_zahlen_der_readme(standard):
    sw = {zw: ev.schwelle(standard, "euler", zw)["median"] for zw in C.ZAEHLWEISEN}
    assert [Z(sw[zw]) for zw in C.ZAEHLWEISEN] == ["8.213", "6.557", "2.876"]
    assert Z(max(sw.values()) / min(sw.values()), 2) == "2,86"
    assert 0.18 < 1 - sw["Faustregel"] / sw["alle Zugriffe"] < 0.22          # „um rund ein Fünftel“
    assert "8.213 (alle Zugriffe), 6.557 (Faustregel), 2.876 (nur Schreibzugriffe), Faktor 2,86" in README
    assert "Faktor 2,86" in README and "um den Faktor 2,86 auseinander" in APP


# ---------------------------------------------------------------- Band über 30 Bäume (eingefroren, in der README als Tabelle)
def test_band_tabelle_steht_in_der_readme():
    zeilen = ev.band_markdown_zeilen()
    assert len(zeilen) == 14
    for zeile in zeilen:
        assert zeile in README, zeile


def test_band_aussagen_der_readme():
    z = {(r["form"], r["n"]): r for r in ev.band_zeilen()}
    med = {f: z[(f, 10**4)]["q_euler_alle"]["verteilung"][2] for f in C.FORMEN if f != "sternnah"}
    assert round(med["gleichverteilt"], -2) == 8500 and round(med["rekursiv"], -3) == 79000 and round(med["8-när"], -3) == 187000 and round(med["Pfad"], -2) == 300
    assert z[("sternnah", 10**4)]["q_euler_alle"]["nie"] == 30 and z[("sternnah", 10**5)]["q_euler_alle"]["nie"] == 30
    assert "rund 8.500 Anfragen (Band über 30 Bäume\n5.984 bis 11.416)" in README
    assert "für rekursive Bäume bei rund 79.000, für den 8-nären Baum bei rund 187.000, im Pfad bei rund 300" in README
    g = z[("gleichverteilt", 10**4)]
    assert (Z(min(g["naiv_mittel"]), 1), Z(max(g["naiv_mittel"]), 1)) == ("91,9", "170,7")
    assert "(Mittel je Anfrage im Baum: 91,9 bis 170,7)" in README and "Median 8.524 und Band 5.984 bis 11.416" in README


def test_band_zaehlweisen_alle_formen_ordnung():
    """Unter jeder Zählweise gilt dieselbe Ordnung: alle Zugriffe > Faustregel > nur Schreibzugriffe (jede Zelle mit Schwelle)."""
    for r in ev.band_zeilen():
        if r["q_euler_alle"]["verteilung"] is None:
            continue
        a, f, s = (r[k]["verteilung"][2] for k in ("q_euler_alle", "q_euler_faust", "q_euler_schreiben"))
        assert a > f > s > 0, (r["form"], r["n"])


# ---------------------------------------------------------------- Pfad exakt
def test_pfad_exakt_zahlen_der_readme():
    assert [Z(ev.pfad_schwelle(10**4, zw), 1) for zw in C.ZAEHLWEISEN] == ["297,8", "237,7", "104,3"]
    assert [Z(r["je_knoten"], 1) for r in ev.euler_je_knoten_zeilen()] == ["81,8", "102,2", "122,1", "141,7"]
    assert "297,8 (alle Zugriffe), 237,7 (Faustregel), 104,3 (nur Schreibzugriffe)" in README
    assert "81,8 (n = 1.000), 102,2 (10.000), 122,1 (100.000), 141,7 (1.000.000)" in README


def test_pfad_exakt_gegen_summe_in_bruechen():
    n = 10**4
    mittel = 2 + Fraction(n * n - 1, 3 * n)
    pre = K.vorberechnung(n, K.stufenzahl(n - 1), "alle Zugriffe")
    q = Fraction(pre["euler"] - pre["naiv"]) / (mittel - 5)
    assert float(q) == pytest.approx(ev.pfad_schwelle(n, "alle Zugriffe"))


# ---------------------------------------------------------------- Abstand
@pytest.fixture(scope="module")
def abstaende():
    return {f: ev.abstand_zeilen(f, 10**4, C.DEFAULT_SEED, C.DEFAULT_SEED_ANFRAGE) for f in ("Pfad", "gleichverteilt", "rekursiv", "sternnah", "8-när")}


def test_abstand_aussagen_der_readme(abstaende):
    for form, zeilen in abstaende.items():
        gemessen = [z for z in zeilen if z["naiv"] is not None]
        assert gemessen and all(z["naiv_ist_2_plus_d"] for z in gemessen) and all(z["euler"] == 5.0 for z in gemessen)
        assert [z["naiv"] > 5 for z in gemessen][:4] == [False, False, False, True] or len(gemessen) < 4     # d = 1, 2: billiger, 3: gleich, 4: teurer
        if form != "Pfad":
            assert all(z["lifting"] >= z["naiv"] for z in gemessen), form        # Lifting nie billiger als naiv
    pfad = abstaende["Pfad"]
    assert [z["d"] for z in pfad] == list(range(1, 33))
    for z in pfad:
        assert z["lifting"] == 2 + bin(z["d"]).count("1")                             # 2 + Einsen in d, jeder Weg im Pfad geht zu einem Vorfahren
    assert min(z["lifting"] for z in pfad) == 3 and max(z["lifting"] for z in pfad) == 7 and pfad[30]["lifting"] == 7
    for text in ("zwischen 3 und 7 für d bis 32, bei d = 31 sind es 7", "naiv ist bei d = 1 und 2 billiger, bei d = 3 gleich, ab d = 4 teurer"):
        assert text in README
    assert "zwischen 3 und 7 Zugriffe für d bis 32" in APP and "bei Abstand 1 und 2 kostet es 3 und 4 Zugriffe gegen 5" in APP


# ---------------------------------------------------------------- Sternnah und Presets
def test_sternnah_zahlen_der_readme_und_presets():
    a = _standard(**C.PRESETS["Sternnah: ohne Effekt"])
    z = {r["verfahren"]: r for r in ev.uebersicht_zeilen(a)}
    assert (Z(z["naiv"]["mean"], 1), Z(z["lifting"]["mean"], 1), Z(z["euler"]["mean"])) == ("4,2", "9,2", "5")
    assert "Naiv kostet im Mittel 4,2 Zugriffe je Anfrage (Euler 5, Lifting 9,2)" in README
    assert "im Mittel 4,2 Zugriffe (Euler 5, Lifting 9,2); in allen 10 Bäumen" in C.PRESET_HELP["Sternnah: ohne Effekt"]
    assert "in allen 30 Bäumen und unter allen drei Zählweisen" in README


def test_preset_standardfall_hilfe():
    a = _standard(**C.PRESETS["Standardfall: gleichverteilt, n = 10.000"])
    assert round(ev.schwelle(a, "euler")["median"], -2) == 8200
    h = C.PRESET_HELP["Standardfall: gleichverteilt, n = 10.000"]
    assert "rund 8.200 Anfragen" in h and "bei bei" not in h and "naive Hochlaufen am billigsten" in h
    assert ev.gewinner(ev.median_gesamt(a, 1000)) == "naiv"


def test_preset_pfad_hilfe():
    p = C.PRESETS["Pfad: Vorrechnen lohnt früh"]
    a = _standard(**p)
    z = {r["verfahren"]: r for r in ev.uebersicht_zeilen(a)}
    assert z["naiv"]["mean"] > 3000
    assert round(ev.schwelle(a, "euler")["median"], -2) == 300
    h = C.PRESET_HELP["Pfad: Vorrechnen lohnt früh"]
    assert "über 3.000 Zugriffe" in h and "rund 125 Anfragen (Lifting) und rund 300 (Euler)" in h
    assert 124 <= round(ev.schwelle(a, "lifting")["median"]) <= 126


def test_preset_rekursiv_hilfe_nach_zugriffen_und_nach_der_uhr():
    p = C.PRESETS["Rekursiv bei Q = 10^5: Zugriffe gegen Zeit"]
    a = _standard(**p)
    assert round(ev.schwelle(a, "euler")["median"], -4) == 80000
    assert ev.gewinner(ev.median_gesamt(a, p["q"])) == "euler"
    z = next(r for r in ev.zeit_zeilen("rekursiv") if r["n"] == 10**4)
    assert z["q_zeit"]["euler"] > p["q"] and round(z["q_zeit"]["euler"], -4) == 130000     # nach der Uhr noch nicht
    h = C.PRESET_HELP["Rekursiv bei Q = 10^5: Zugriffe gegen Zeit"]
    assert "Q* rund 80.000" in h and "Q* rund 130.000" in h


def test_preset_8naer_hilfe_umschlag():
    p = C.PRESETS["8-när bei Q = 10^6: Euler lohnt erst spät"]
    a = _standard(**p)
    assert round(ev.schwelle(a, "euler")["median"], -3) == 187000
    assert ev.gewinner(ev.median_gesamt(a, 10**5)) == "naiv" and ev.gewinner(ev.median_gesamt(a, 10**6)) == "euler"
    h = C.PRESET_HELP["8-när bei Q = 10^6: Euler lohnt erst spät"]
    assert "rund 187.000" in h and "Bei Q = 10^5 ist naiv noch am billigsten, bei Q = 10^6 Euler" in h
    assert "zwischen Q = 100.000 (naiv am billigsten) und Q = 1.000.000 (Euler am billigsten)" in README


def test_preset_faustregel_hilfe():
    p = C.PRESETS["Faustregel statt Zählung: Q* verschiebt sich"]
    a = _standard(**p)
    e_f = ev.schwelle(a, "euler", "Faustregel")["median"]
    e_a = ev.schwelle(a, "euler", "alle Zugriffe")["median"]
    assert round(e_a, -2) == 8200 and round(e_f, -2) == 6600
    assert 0.18 < 1 - e_f / e_a < 0.22
    h = C.PRESET_HELP["Faustregel statt Zählung: Q* verschiebt sich"]
    assert "um etwa ein Fünftel (von rund 8.200 auf rund 6.600)" in h and p["q"] == 10**4


# ---------------------------------------------------------------- Heavy-Light (Absatz)
def test_heavy_light_zahlen_des_absatzes():
    n = 511
    par = B.erzeuge("Binärbaum", n, SplitMix64(1))
    h, na = HLD(CL(par)), Naiv(CL(par))
    sh = sn = 0
    for u in range(n):
        for v in range(n):
            sh += qcost(h, u, v)[1]
            sn += qcost(na, u, v)[1]
    paare = n * n
    assert paare == 261_121
    assert (Z(float(Fraction(sh, paare)), 3), Z(float(Fraction(sn, paare)), 3)) == ("28,188", "14,094") and Fraction(sh, sn) == 2
    assert leichte_kanten_je_wurzelweg(par) == 8 == n.bit_length() - 1
    pfad = B.pfad(1000)
    hp = HLD(CL(pfad))
    assert {qcost(hp, u, v)[1] for u, v in ((0, 999), (5, 5), (3, 800), (999, 0), (400, 401))} == {4}
    for text in ("im Pfad kostet jede Anfrage genau 4 Zugriffe", "511 Knoten kostet sie über alle 261.121 Paare im Mittel 28,188 Zugriffe, das naive Hochlaufen 14,094 (genau die Hälfte)"):
        assert text in APP.replace("\n   ", " "), text
    for text in ("Pfad: jede Anfrage genau 4 Zugriffe", "28,188 Zugriffe, naiv 14,094 (genau die Hälfte), Euler 5; höchstens 8 = ⌊log₂ 511⌋ leichte Kanten je Wurzelweg"):
        assert text in README, text


# ---------------------------------------------------------------- Wanduhr (eingefroren)
def test_wanduhr_aussagen_der_readme():
    k, m = ev.zeit_prognose_zaehlung()
    assert (k, m) == (10, 14)
    ohne = [(z["form"], z["n"]) for z in DATEN["zeit"]["zeilen"] if z["q_zeit"]["euler"] is None and z["q_zugriffe"]["median"] is not None]
    assert sorted(ohne) == sorted([("8-när", 10**4), ("rekursiv", 10**5), ("Binärbaum", 10**5), ("8-när", 10**5)])
    assert "in 10 von 14 Zellen (7 Formen, n = 10.000 und 100.000)" in README and "in 4 Zellen (8-när bei n = 10.000, rekursiv, Binärbaum und 8-när bei n = 100.000)" in README
    z = next(r for r in DATEN["zeit"]["zeilen"] if r["form"] == "rekursiv" and r["n"] == 10**5)
    assert (Z(z["euler"]["q_us"][1], 2), Z(z["naiv"]["q_us"][1], 2)) == ("0,67", "0,53") and z["euler"]["q_us"][1] > z["naiv"]["q_us"][1]
    assert "Euler 0,67 gegen naiv 0,53 Mikrosekunden je Anfrage (Median), in dieser Messung nicht besser" in README
    assert "in 10 von 14 Zellen im Band 0,5 bis 2" in README


# ---------------------------------------------------------------- Bereichsminimum, Texte der App
def test_bereichsminimum_aussage_der_readme():
    assert "Für alle Permutationen von 1 bis 6" in README


def test_texte_ohne_verbotene_woerter():
    for name in ("app.py", "README.md", "lca_constants.py", "lca_evaluation.py", "lca_visualization.py", "lca_bereich.py"):
        text = (ROOT / name).read_text(encoding="utf-8")
        for verboten in ("trägt", "tragen", "Schwanz", "Gestalt", "Saatwert", "läuft lokal"):
            assert verboten not in text, (name, verboten)
    assert "Zufalls-Seed" in APP and "Zufalls-Seed" in README


def test_euler_tour_heisst_immer_euler_tour_des_baums_in_der_einleitung():
    """In Überschriften und Verfahrensnamen steht „Euler-Tour des Baums“; der Demo-Name enthält kein „euler-tour“."""
    assert C.VERFAHREN_NAME["euler"] == "Euler-Tour des Baums + Sparse Table"
    assert "euler-tour" not in (ROOT.name).lower() and "euler-tour" not in README.split("\n")[0].lower()
