"""Verdikte an von Hand gesetzten Werten (DEMO-PLAYBOOK §12): jede Zahl im Text und jede Schwelle der Art steht hier.

Ein Verdikt ist eine reine Funktion (Art, Text) und bekommt gerechnete Zahlen, nicht Seeds. Handwerte: ein Baum mit Vorberechnung naiv 30, Lifting 129, Euler 466 (der 11-Knoten-Baum der Demo)
und Zugriffen je Anfrage 10, 8 und 5: Q* Euler gegen naiv = (466 − 30) ÷ (10 − 5) = 87,2; Q* Lifting gegen naiv = (129 − 30) ÷ (10 − 8) = 49,5."""

import pytest

import lca_constants as C
import lca_evaluation as ev


def _a(zaehlweise="alle Zugriffe", q=100, bäume=None, form="gleichverteilt", n=11):
    pre = {"alle Zugriffe": {"naiv": 30, "lifting": 129, "euler": 466}, "Faustregel": {"naiv": 33, "lifting": 110, "euler": 261},
           "nur Schreibzugriffe": {"naiv": 10, "lifting": 43, "euler": 173}}
    baeume = bäume or [{"pre": pre, "mean": {"naiv": 10.0, "lifting": 8.0, "euler": 5.0}, "se": {"naiv": 0.5, "lifting": 0.2, "euler": 0.0}}]
    return {"settings": ev.Settings(form=form, n=n, q=q, zaehlweise=zaehlweise), "baeume": baeume}


def test_zahl_deutsche_schreibweise():
    assert ev.zahl(1234567) == "1.234.567" and ev.zahl(12.345, 2) == "12,35" and ev.zahl(0.5, 1) == "0,5" and ev.zahl(87.2) == "87"


def test_median_gerade_und_ungerade():
    assert ev.median([3, 1, 2]) == 2 and ev.median([4, 1, 2, 3]) == 2.5


def test_gesamtkosten_und_gewinner_nach_q():
    a = _a()
    assert ev.gesamt(a, 100) == {"naiv": [1030], "lifting": [929], "euler": [966]}
    assert ev.gewinner(ev.median_gesamt(a, 100)) == "lifting"
    assert ev.gewinner(ev.median_gesamt(a, 10)) == "naiv"          # 130 gegen 209 und 516
    assert ev.gewinner(ev.median_gesamt(a, 1000)) == "euler"       # 5466 gegen 8129 und 10030
    assert ev.gewinner({"naiv": 5, "lifting": 5, "euler": 5}) == "naiv"       # Gleichstand: das einfachere Verfahren


def test_schwellen_von_hand():
    a = _a()
    assert ev.q_sterne(a, "euler") == [pytest.approx(87.2)]
    assert ev.q_sterne(a, "lifting") == [pytest.approx(49.5)]
    assert ev.schwelle(a, "euler")["median"] == pytest.approx(87.2)
    # Faustregel: (261 − 33) ÷ 5 = 45,6 ; nur Schreibzugriffe: (173 − 10) ÷ 5 = 32,6
    assert ev.q_sterne(a, "euler", "Faustregel") == [pytest.approx(45.6)]
    assert ev.q_sterne(a, "euler", "nur Schreibzugriffe") == [pytest.approx(32.6)]


def test_schwelle_nie_wenn_mittel_nicht_kleiner():
    baum = {"pre": {"alle Zugriffe": {"naiv": 30, "lifting": 129, "euler": 466}}, "mean": {"naiv": 4.0, "lifting": 9.0, "euler": 5.0}, "se": {}}
    a = _a(bäume=[baum, dict(baum)])
    sw = ev.schwelle(a, "euler")
    assert sw["median"] is None and sw["nie"] == 2 and sw["von"] == 2
    assert ev.schwelle_text(sw) == "nie (in allen 2 Bäumen)"


def test_schwelle_text_mit_band_und_gemischten_baeumen():
    bs = [{"pre": {"alle Zugriffe": {"naiv": 30, "lifting": 129, "euler": 466}}, "mean": {"naiv": m, "lifting": 8.0, "euler": 5.0}, "se": {}} for m in (10.0, 12.0, 4.0)]
    sw = ev.schwelle(_a(bäume=bs), "euler")
    assert sw["nie"] == 1 and sw["von"] == 3 and sw["lo"] == pytest.approx(436 / 7) and sw["hi"] == pytest.approx(87.2)
    assert ev.schwelle_text(sw) == "75 (Band 62 bis 87); in 1 von 3 Bäumen nie"
    assert ev.schwelle_text({"nie": 0, "von": 1, "median": 87.2, "lo": 87.2, "hi": 87.2}) == "87"


def test_verdict_wann_zweige_und_zahlen():
    kind, text = ev.verdict_wann(_a(), q=10)
    assert kind == "info" and "Bei Q = 10 Anfragen lohnt sich keine Vorberechnung" in text and "(130 Zugriffe; Lifting 209, Euler 516)" in text and "10,0 Zugriffe" in text
    assert "In 1 von 1 Bäumen" in text and "Zählweise" not in text and "alle Zugriffe" in text
    kind, text = ev.verdict_wann(_a(), q=100)
    assert kind == "success" and "Binary Lifting am billigsten: 929 Zugriffe, das naive Hochlaufen 1.030" in text and "in 1 von 1 Bäumen ist Lifting das billigste, in 0 das naive" in text
    kind, text = ev.verdict_wann(_a(), q=1000)
    assert kind == "success" and "Euler-Tour des Baums + Sparse Table am billigsten: 5.466 Zugriffe, das naive Hochlaufen 10.030" in text
    assert "beschriftet, gleichverteilt unter allen n^(n−2) Bäumen" in text           # die Zählung der Bäume steht im Verdikt


def test_verdict_kernfrage_text_nennt_beide_schwellen_und_das_verhaeltnis_der_vorberechnung():
    text = ev.verdict_kernfrage_text(_a())
    assert "Euler gegen naiv 87" in text and "Lifting gegen naiv 50" in text and "das 15,5-Fache" in text      # 466 ÷ 30 = 15,53


def test_verdict_falle_faktor_und_grenze():
    kind, text = ev.verdict_falle(_a())
    # Euler: alle 87,2 ; Faustregel 45,6 ; nur Schreiben 32,6 -> Faktor 87,2 ÷ 32,6 = 2,67 über 2
    assert kind == "success" and "zwischen 33 (nur Schreibzugriffe) und 87 (alle Zugriffe), Faktor 2,67" in text and "Nur die Größenordnung gilt" in text
    # nahe beieinander: Faustregel und alle Zugriffe gleich, Schreiben knapp darunter -> Faktor unter 2
    baum = {"pre": {"alle Zugriffe": {"naiv": 30, "lifting": 129, "euler": 100}, "Faustregel": {"naiv": 30, "lifting": 129, "euler": 100}, "nur Schreibzugriffe": {"naiv": 30, "lifting": 129, "euler": 70}},
            "mean": {"naiv": 10.0, "lifting": 8.0, "euler": 5.0}, "se": {}}
    kind, text = ev.verdict_falle(_a(bäume=[baum]))
    assert kind == "info" and "Faktor 1,75" in text and "um weniger als den Faktor 2" in text      # 70 ÷ 40 = 1,75
    baum_nie = {"pre": baum["pre"], "mean": {"naiv": 4.0, "lifting": 8.0, "euler": 5.0}, "se": {}}
    kind, text = ev.verdict_falle(_a(bäume=[baum_nie]))
    assert kind == "info" and "unter keiner der drei Zählweisen eine Schwelle" in text


def test_verdict_abstand_genau_zwei_plus_d_und_ab_wann_billiger():
    zeilen = [{"d": d, "gefunden": 1000, "versuche": 1000, "naiv": 2.0 + d, "lifting": 3.0 + d, "euler": 5.0, "naiv_ist_2_plus_d": True} for d in range(1, 5)]
    kind, text = ev.verdict_abstand(zeilen, "Pfad")
    assert kind == "success" and "genau 2 + d Zugriffe (geprüft an 4.000 Wegen)" in text
    assert "gleich teuer wie naiv bei d = 3; naiv ist erst ab d = 4 teurer als die Euler-Tour" in text
    assert "das Lifting ist im Mittel in keinem gemessenen d billiger als naiv (einzelne senkrechte Wege sind billiger)" in text
    zeilen[3]["lifting"] = 3.0
    assert "das Lifting ist im Mittel ab d = 4 billiger als naiv" in ev.verdict_abstand(zeilen, "Pfad")[1]


def test_verdict_abstand_nicht_gemessen_und_widerspruch():
    zeilen = [{"d": 1, "gefunden": 1000, "versuche": 1000, "naiv": 3.0, "lifting": 3.0, "euler": 5.0, "naiv_ist_2_plus_d": True},
              {"d": 2, "gefunden": 4, "versuche": 20000, "naiv": None, "lifting": None, "euler": None, "naiv_ist_2_plus_d": None}]
    kind, text = ev.verdict_abstand(zeilen, "sternnah")
    assert kind == "success" and "Nicht gemessen (weniger als 30 Wege gefunden): d = 2." in text and "naiv ist in keinem gemessenen d teurer als die Euler-Tour" in text
    zeilen[0]["naiv_ist_2_plus_d"] = False
    assert ev.verdict_abstand(zeilen, "sternnah")[0] == "warning"
    nichts = [{"d": 1, "gefunden": 0, "versuche": 5, "naiv": None, "lifting": None, "euler": None, "naiv_ist_2_plus_d": None}]
    assert ev.verdict_abstand(nichts, "Pfad")[0] == "warning"


def test_verdict_bereich():
    br = {"feld": [3, 1, 2], "i": 0, "j": 2, "lca": 1, "minimum": 1, "gesamt": 6, "stimmt": 6}
    kind, text = ev.verdict_bereich(br)
    assert kind == "success" and "Für alle 6 Bereiche des Feldes mit 3 Positionen" in text and "LCA an Position 1, kleinster Wert an Position 1 (gleich)" in text
    assert ev.verdict_bereich({**br, "stimmt": 5})[0] == "warning"


def test_verdict_zeit_kind_ist_immer_eine_beobachtung():
    kind, text = ev.verdict_zeit("rekursiv")
    assert kind == "info" and "Beobachtung" in text and "reines Python, ein Rechner" in text


def test_pfad_exakt_und_zaehlweisen_reihenfolge():
    assert ev.pfad_mittel_naiv(10) == pytest.approx(2 + 99 / 30)
    # Zählweise verschiebt Q*: alle Zugriffe > Faustregel > nur Schreibzugriffe im Pfad
    q = [ev.pfad_schwelle(10**4, zw) for zw in C.ZAEHLWEISEN]
    assert q[0] > q[1] > q[2] > 0
