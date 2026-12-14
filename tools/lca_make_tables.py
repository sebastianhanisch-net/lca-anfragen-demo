"""Erzeugt die eingefrorenen Tabellen `lca_tables.json` (Messungen der Demo, die live zu teuer oder plattformabhängig sind) und prüft sie (`--check`).

Aufruf (Ordner der Demo, OMP_NUM_THREADS=1; jeder Aufruf mit `< /dev/null`):
    python tools/lca_make_tables.py --only band|zeit      # ein Abschnitt, schreibt/aktualisiert lca_tables.json
    python tools/lca_make_tables.py --check [--only ...]  # rechnet die deterministischen Teile (Band: Zugriffe, Q*) neu und vergleicht; die Zeiten nur auf Aufbau und Ordnung

Entscheidungskriterien, vor dem Lauf festgelegt (DEMO-PLAYBOOK §4, §11a):
  * Zähleinheit überall Feldzugriffe (Vorberechnung mitgezählt) und Anfragen; Zeiten (Sekunden) stehen getrennt, nie in einer Spalte mit Zugriffen.
  * Band: je Form und n (10^4, 10^5) 30 Bäume (Zufalls-Seed 35 · 1000 + t), je Baum 1.000 gleichverteilte Paare (Anfrage-Zufalls-Seed 7 · 1000 + t). Q* (Euler gegen naiv, Lifting gegen naiv) je Baum;
    ausgewiesen werden Minimum, 5 %-Quantil, Median, 95 %-Quantil, Maximum und die Zahl der Bäume ohne Schwelle („nie“). Eine Einzelzahl ohne Band wird nicht berichtet.
  * Wanduhr: reines Python (`lca_schnell`), ohne Zähler; je Zelle (Form, n) 5 Bäume bei n = 10^4 (1.000 Paare, je Baum 7 Wiederholungen) und 3 Bäume bei n = 10^5 (300 Paare, je Baum
    5 Wiederholungen) von Vorberechnung und Anfragen; ausgewiesen werden Minimum, Median, Maximum über alle Wiederholungen aller Bäume. Wanduhr-Q* aus den Medianen (Euler gegen naiv); „nie“, wenn die Anfrage
    nach Median nicht schneller ist. Als „Zählung prognostiziert die Zeit“ gilt eine Zelle, wenn Q* nach Zeit zwischen dem 0,5- und 2-Fachen von Q* nach Zugriffen (Median der Bäume derselben
    Zelle, gleiche Paare) liegt, oder beide „nie“ sind. Die Zahl dieser Zellen wird gezählt und berichtet; die Botschaft folgt der Zählung, nicht umgekehrt.
Zeiten gelten für den Rechner, der die Tabellen erzeugt hat (Windows, Python 3.14, ein Prozess, belastet durch parallele Arbeit anderer Sitzungen): Verteilung, keine Konstante."""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True

import numpy as np  # noqa: E402

import lca_constants as C  # noqa: E402
import lca_kosten as K  # noqa: E402
import lca_schnell as S  # noqa: E402
from lca_baeume import erzeuge  # noqa: E402
from lca_rng import SplitMix64  # noqa: E402

DATEI = ROOT / "lca_tables.json"
T0 = time.time()
SEED, SEED_ANFRAGE = C.DEFAULT_SEED, C.DEFAULT_SEED_ANFRAGE
BAND_BAEUME = 30
BAND_N = (10**4, 10**5)
ZEIT_ZELLEN = ((10**4, 5, 1000, 7), (10**5, 3, 300, 5))   # (n, Bäume, Paare, Wiederholungen je Baum)
PROGNOSE_BAND = (0.5, 2.0)                               # Q* nach Zeit ÷ Q* nach Zugriffen


def lade():
    return json.loads(DATEI.read_text(encoding="utf-8")) if DATEI.exists() else {}


def speichere(daten):
    DATEI.write_text(json.dumps(daten, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def q3(xs):
    xs = sorted(xs)
    return [xs[0], xs[len(xs) // 2], xs[-1]]


def quantil(xs, p):
    """Quantil mit linearer Interpolation (wie numpy, Methode „linear“)."""
    return float(np.quantile(np.asarray(xs, dtype=np.float64), p))


# ---------------------------------------------------------------- 1. Band über Bäume (Zugriffe)
def zelle_band(form, n):
    baeume = [K.baum_messung(form, n, SEED, SEED_ANFRAGE, t) for t in range(BAND_BAEUME)]
    zeile = {"form": form, "n": n, "baeume": BAND_BAEUME, "paare": C.PAARE,
             "naiv_mittel": [b["mean"]["naiv"] for b in baeume], "lifting_mittel": [b["mean"]["lifting"] for b in baeume],
             "hoechste_tiefe": [b["hoechste_tiefe"] for b in baeume], "L": [b["L"] for b in baeume]}
    for zw_name, zw in (("alle", "alle Zugriffe"), ("faust", "Faustregel"), ("schreiben", "nur Schreibzugriffe")):
        for verf in ("euler", "lifting"):
            qs = [K.break_even(b["pre"][zw][verf], b["mean"][verf], b["pre"][zw]["naiv"], b["mean"]["naiv"]) for b in baeume]
            gueltig = [q for q in qs if q is not None]
            zeile[f"q_{verf}_{zw_name}"] = {"nie": len(qs) - len(gueltig),
                                            "verteilung": [min(gueltig), quantil(gueltig, 0.05), quantil(gueltig, 0.5), quantil(gueltig, 0.95), max(gueltig)] if gueltig else None}
    pre = baeume[0]["pre"]["alle Zugriffe"]
    zeile["vorberechnung_alle"] = {"naiv": pre["naiv"], "euler": pre["euler"]}   # hängt bei Euler nur von n ab (naiv ebenso)
    zeile["naiv_verteilung"] = [float(min(zeile["naiv_mittel"])), quantil(zeile["naiv_mittel"], 0.5), float(max(zeile["naiv_mittel"]))]
    return zeile


def abschnitt_band():
    zeilen = []
    for n in BAND_N:
        for form in C.FORMEN:
            t = time.time()
            zeilen.append(zelle_band(form, n))
            q = zeilen[-1]["q_euler_alle"]
            print(f"band n={n} {form}: Q*(Euler/naiv, alle Zugriffe) {q['verteilung']} nie={q['nie']} ({time.time() - t:.1f} s)", flush=True)
    return {"beschreibung": f"Band über {BAND_BAEUME} Bäume je Form und n: Q* (Euler und Lifting gegen naiv) in Anfragen, Zählweisen alle Zugriffe / Faustregel / nur Schreibzugriffe; "
                            f"Verteilung = [Minimum, 5 %, Median, 95 %, Maximum] über die Bäume mit Schwelle; Baum-Zufalls-Seed {SEED} · 1000 + t, Anfrage-Zufalls-Seed {SEED_ANFRAGE} · 1000 + t, "
                            f"{C.PAARE} Paare je Baum", "zeilen": zeilen}


# ---------------------------------------------------------------- 2. Wanduhr (reines Python)
def zeit_baum(par, us, vs, wdh):
    """Je Verfahren und Wiederholung: Vorberechnung in Sekunden und Anfragen in Mikrosekunden je Anfrage; Antworten werden gegen naiv geprüft."""
    ergebnis = {}
    antworten = {}
    for name, (auf, anf) in S.VERFAHREN.items():
        pre, qs = [], []
        for _ in range(wdh):
            t = time.perf_counter()
            st = auf(par)
            pre.append(time.perf_counter() - t)
            t = time.perf_counter()
            res = [anf(st, u, v) for u, v in zip(us, vs)]
            qs.append((time.perf_counter() - t) / len(us) * 1e6)
        antworten[name] = res
        ergebnis[name] = {"pre_s": pre, "q_us": qs}
    if not (antworten["naiv"] == antworten["lifting"] == antworten["euler"]):
        raise AssertionError("die drei Verfahren antworten verschieden")
    return ergebnis


def median(xs):
    return sorted(xs)[len(xs) // 2]


def zelle_zeit(form, n, baeume, paare, wdh):
    pool = {v: {"pre_s": [], "q_us": []} for v in C.VERFAHREN}
    zugriffe_q = []
    for t in range(baeume):
        par = erzeuge(form, n, SplitMix64(SEED * C.SEED_FAKTOR + t))
        us, vs = K.ziehe_paare(n, SplitMix64(SEED_ANFRAGE * C.SEED_FAKTOR + t), paare)
        r = zeit_baum(par, us, vs, wdh)
        for v in C.VERFAHREN:
            pool[v]["pre_s"] += r[v]["pre_s"]
            pool[v]["q_us"] += r[v]["q_us"]
        m = K.baum_messung(form, n, SEED, SEED_ANFRAGE, t, paare=paare)
        zugriffe_q.append(K.break_even(m["pre"]["alle Zugriffe"]["euler"], m["mean"]["euler"], m["pre"]["alle Zugriffe"]["naiv"], m["mean"]["naiv"]))
    zeile = {"form": form, "n": n, "baeume": baeume, "paare": paare, "wiederholungen": wdh}
    for v in C.VERFAHREN:
        zeile[v] = {"pre_s": q3(pool[v]["pre_s"]), "q_us": q3(pool[v]["q_us"])}
    gueltig = [q for q in zugriffe_q if q is not None]
    zeile["q_zugriffe"] = {"nie": len(zugriffe_q) - len(gueltig), "median": median(gueltig) if gueltig else None}
    zeile["q_zeit"] = {v: K.break_even(zeile[v]["pre_s"][1], zeile[v]["q_us"][1] * 1e-6, zeile["naiv"]["pre_s"][1], zeile["naiv"]["q_us"][1] * 1e-6) for v in ("euler", "lifting")}
    return zeile


def prognose_stimmt(zeile):
    """True, wenn Q* nach Zeit (Euler gegen naiv) im Band PROGNOSE_BAND um Q* nach Zugriffen liegt oder beide „nie“ sind."""
    qz, qt = zeile["q_zugriffe"]["median"], zeile["q_zeit"]["euler"]
    if zeile["q_zugriffe"]["nie"] > 0 and qz is None:
        return qt is None
    if qz is None or qt is None:
        return False
    return PROGNOSE_BAND[0] <= qt / qz <= PROGNOSE_BAND[1]


def abschnitt_zeit():
    zeilen = []
    for n, baeume, paare, wdh in ZEIT_ZELLEN:
        for form in C.FORMEN:
            t = time.time()
            zeilen.append(zelle_zeit(form, n, baeume, paare, wdh))
            z = zeilen[-1]
            print(f"zeit n={n} {form}: Q* Zugriffe {z['q_zugriffe']} Zeit {z['q_zeit']['euler']} Prognose {prognose_stimmt(z)} ({time.time() - t:.1f} s)", flush=True)
    return {"beschreibung": "Wanduhr in reinem Python (ohne Zähler): Vorberechnung in Sekunden und Anfrage in Mikrosekunden je Anfrage, [Minimum, Median, Maximum] über alle Wiederholungen aller Bäume; "
                            "Q* nach Zeit aus den Medianen, Q* nach Zugriffen aus denselben Bäumen und Paaren (Median der Bäume; „nie“ = Zahl der Bäume ohne Schwelle)",
            "prognose_band": list(PROGNOSE_BAND), "zeilen": zeilen}


ABSCHNITTE = {"band": abschnitt_band, "zeit": abschnitt_zeit}
DETERMINISTISCH = ("band",)


def gleich(a, b, rel=1e-9):
    """Strukturgleich; Zahlen bis auf die relative Toleranz `rel` (andere numpy-Version oder Plattform dürfen in der letzten Stelle abweichen)."""
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(gleich(a[k], b[k], rel) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(gleich(x, y, rel) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return abs(a - b) <= rel * max(abs(a), abs(b), 1e-300)
    return a == b


def zelle_zugriffe_zeit(z):
    """Q* nach Zugriffen (Euler gegen naiv) der Wanduhr-Zelle neu gerechnet (deterministisch): {"nie": …, "median": …}."""
    qs = []
    for t in range(z["baeume"]):
        m = K.baum_messung(z["form"], z["n"], SEED, SEED_ANFRAGE, t, paare=z["paare"])
        qs.append(K.break_even(m["pre"]["alle Zugriffe"]["euler"], m["mean"]["euler"], m["pre"]["alle Zugriffe"]["naiv"], m["mean"]["naiv"]))
    gueltig = [q for q in qs if q is not None]
    return {"nie": len(qs) - len(gueltig), "median": median(gueltig) if gueltig else None}


def check(namen):
    daten = lade()
    fehler = 0
    for name in namen:
        if name not in daten:
            print(f"FEHLT: {name}")
            fehler += 1
            continue
        if name == "band":
            for z in daten["band"]["zeilen"]:
                neu = zelle_band(z["form"], z["n"])
                if not gleich(neu, z):
                    print(f"ABWEICHUNG band {z['form']} n={z['n']}")
                    fehler += 1
        elif name == "zeit":
            for z in daten["zeit"]["zeilen"]:
                for v in C.VERFAHREN:
                    lo, mid, hi = z[v]["pre_s"]
                    lo2, mid2, hi2 = z[v]["q_us"]
                    if not (0 < lo <= mid <= hi and 0 < lo2 <= mid2 <= hi2):
                        print(f"ABWEICHUNG zeit (Ordnung) {z['form']} n={z['n']} {v}")
                        fehler += 1
                if not gleich(zelle_zugriffe_zeit(z), z["q_zugriffe"]):
                    print(f"ABWEICHUNG zeit (Q* nach Zugriffen) {z['form']} n={z['n']}")
                    fehler += 1
        print(f"geprüft: {name}", flush=True)
    print(f"GESAMT: {len(namen)} Abschnitte geprüft, {fehler} Abweichungen")
    return fehler


def main(argv):
    namen = list(ABSCHNITTE)
    if "--only" in argv:
        namen = [argv[argv.index("--only") + 1]]
    if "--check" in argv:
        return 1 if check(namen) else 0
    daten = lade()
    for name in namen:
        t = time.time()
        daten[name] = ABSCHNITTE[name]()
        daten.setdefault("meta", {})["numpy"] = np.__version__
        daten["meta"]["python"] = sys.version.split()[0]
        speichere(daten)
        print(f"== {name} fertig in {time.time() - t:.1f} s", flush=True)
    print(f"Gesamtlaufzeit {time.time() - T0:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
