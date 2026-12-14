"""Auswertung: Kennzahlen, Schwellen Q* und Verdikt-Texte (reine Funktionen aus gerechneten Zahlen, DEMO-PLAYBOOK §2).

Zähleinheit: Feldzugriffe (Vorberechnung mitgezählt); Q (Zahl der Anfragen) ist eine Rechengröße, die App führt nicht Q Anfragen aus, sondern rechnet Gesamtkosten(Q) = Vorberechnung + Q · Mittel je Anfrage
(Mittel aus 1.000 gleichverteilten Paaren je Baum, Band über die Bäume). Die Zählung der Bäume (Zählweise) steht in `lca_baeume`."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import lca_baeume as B
import lca_constants as C
import lca_kosten as K
import lca_verfahren as V
from lca_rng import SplitMix64

TABELLEN = Path(__file__).resolve().parent / "lca_tables.json"
ZAEHLWEISE_FAKTOR_GRENZE = 2.0   # vorab festgelegt: ändert die Zählweise Q* um mehr als diesen Faktor, gilt Q* nur als Größenordnung
BEISPIEL_PARE = ((7, 5), (10, 9), (7, 10), (7, 4), (9, 9), (2, 10))


class Settings(NamedTuple):
    form: str = C.DEFAULT_FORM
    n: int = C.DEFAULT_N
    q: int = C.DEFAULT_Q
    seed: int = C.DEFAULT_SEED
    seed_anfrage: int = C.DEFAULT_SEED_ANFRAGE
    baeume: int = C.DEFAULT_BAEUME
    zaehlweise: str = C.DEFAULT_ZAEHLWEISE


def zahl(x, stellen: int = 0) -> str:
    """Zahl mit Punkt als Tausendertrenner und Komma als Dezimalzeichen (deutsche Schreibweise)."""
    s = f"{x:,.{stellen}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def median(xs):
    xs = sorted(xs)
    m = len(xs)
    return xs[m // 2] if m % 2 else (xs[m // 2 - 1] + xs[m // 2]) / 2


def baeume_text(b: int) -> str:
    return "1 Baum" if b == 1 else f"{b} Bäumen"


@lru_cache(maxsize=1)
def lade_tabellen() -> dict:
    return json.loads(TABELLEN.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- Hauptansicht: Gesamtkosten und Schwelle Q*
def analyse(s: Settings) -> dict:
    """Je Baum (b Bäume): Mittel und Standardfehler der Zugriffe je Anfrage, Vorberechnung je Zählweise."""
    return {"settings": s, "baeume": [K.baum_messung(s.form, s.n, s.seed, s.seed_anfrage, t) for t in range(s.baeume)]}


def gesamt(a: dict, q: float, zw: str | None = None) -> dict:
    """Gesamtkosten (Vorberechnung + q · Mittel je Anfrage) je Verfahren, eine Zahl je Baum."""
    zw = zw or a["settings"].zaehlweise
    return {v: [b["pre"][zw][v] + q * b["mean"][v] for b in a["baeume"]] for v in C.VERFAHREN}


def median_gesamt(a: dict, q: float, zw: str | None = None) -> dict:
    return {v: median(xs) for v, xs in gesamt(a, q, zw).items()}


def gewinner(med: dict) -> str:
    """Billigstes Verfahren nach den Medianen; bei Gleichstand das einfachere (Reihenfolge naiv, Lifting, Euler)."""
    return min(C.VERFAHREN, key=lambda v: (med[v], C.VERFAHREN.index(v)))


def gewinner_je_baum(a: dict, q: float, zw: str | None = None) -> dict:
    g = gesamt(a, q, zw)
    zaehl = {v: 0 for v in C.VERFAHREN}
    for t in range(len(a["baeume"])):
        zaehl[min(C.VERFAHREN, key=lambda v: (g[v][t], C.VERFAHREN.index(v)))] += 1
    return zaehl


def q_sterne(a: dict, verfahren: str, zw: str | None = None) -> list:
    """Q* je Baum (Verfahren gegen naiv); None = „nie“."""
    zw = zw or a["settings"].zaehlweise
    return [K.break_even(b["pre"][zw][verfahren], b["mean"][verfahren], b["pre"][zw]["naiv"], b["mean"]["naiv"]) for b in a["baeume"]]


def schwelle(a: dict, verfahren: str, zw: str | None = None) -> dict:
    """Median, Minimum, Maximum von Q* über die Bäume mit Schwelle und die Zahl der Bäume ohne Schwelle."""
    qs = q_sterne(a, verfahren, zw)
    gueltig = [q for q in qs if q is not None]
    if not gueltig:
        return {"nie": len(qs), "von": len(qs), "median": None, "lo": None, "hi": None}
    return {"nie": len(qs) - len(gueltig), "von": len(qs), "median": median(gueltig), "lo": min(gueltig), "hi": max(gueltig)}


def schwelle_text(sw: dict) -> str:
    """„Median (Band lo bis hi)“, „nie“ oder ein Satz über gemischte Bäume."""
    if sw["median"] is None:
        return f"nie (in allen {sw['von']} Bäumen)" if sw["von"] > 1 else "nie"
    text = f"{zahl(sw['median'])} (Band {zahl(sw['lo'])} bis {zahl(sw['hi'])})" if sw["von"] - sw["nie"] > 1 else zahl(sw["median"])
    if sw["nie"]:
        text += f"; in {sw['nie']} von {sw['von']} Bäumen nie"
    return text


def uebersicht_zeilen(a: dict) -> list[dict]:
    """Zeilen der Tabelle: Vorberechnung (Median über Bäume), Zugriffe je Anfrage (Median der Baummittel, Band, Standardfehler im ersten Baum) und Schwelle gegen naiv."""
    zw = a["settings"].zaehlweise
    zeilen = []
    for v in C.VERFAHREN:
        means = [b["mean"][v] for b in a["baeume"]]
        zeilen.append({
            "verfahren": v, "pre": median([b["pre"][zw][v] for b in a["baeume"]]),
            "mean": median(means), "lo": min(means), "hi": max(means), "se": a["baeume"][0]["se"][v],
            "schwelle": None if v == "naiv" else schwelle(a, v),
        })
    return zeilen


def verdict_wann(a: dict, q: int | None = None) -> tuple[str, str]:
    """Kernfrage der Hauptansicht: Welches Verfahren ist bei q Anfragen am billigsten (Gesamtkosten, Median über die Bäume)? ('success' | 'info', Text)."""
    s = a["settings"]
    q = s.q if q is None else q
    med = median_gesamt(a, q)
    best = gewinner(med)
    b = len(a["baeume"])
    zaehl = gewinner_je_baum(a, q)
    mean_n = median([bb["mean"]["naiv"] for bb in a["baeume"]])
    mean_l = median([bb["mean"]["lifting"] for bb in a["baeume"]])
    rahmen = (f"Zähleinheit Feldzugriffe, Vorberechnung mitgezählt ({s.zaehlweise}), Mittel je Baum aus {C.PAARE} gleichverteilten Paaren, Median über {baeume_text(b)} "
              f"(Baumform {s.form}: {C.FORM_ZAEHLUNG[s.form]}).")
    if best == "naiv":
        return "info", (f"Bei Q = {zahl(q)} Anfragen lohnt sich keine Vorberechnung: Das naive Hochlaufen ist am billigsten ({zahl(med['naiv'])} Zugriffe; Lifting {zahl(med['lifting'])}, "
                        f"Euler {zahl(med['euler'])}). Das naive Hochlaufen kostet je Anfrage im Mittel {zahl(mean_n, 1)} Zugriffe, das Lifting {zahl(mean_l, 1)}, die Euler-Tour 5. "
                        f"In {zaehl['naiv']} von {b} Bäumen ist es das billigste. {rahmen}")
    return "success", (f"Bei Q = {zahl(q)} Anfragen ist {C.VERFAHREN_NAME[best]} am billigsten: {zahl(med[best])} Zugriffe, das naive Hochlaufen {zahl(med['naiv'])} "
                       f"(in {zaehl[best]} von {b} Bäumen ist {C.VERFAHREN_KURZ[best]} das billigste, in {zaehl['naiv']} das naive). {rahmen}")


def verdict_kernfrage_text(a: dict) -> str:
    """Satz unter dem Diagramm: Schwellen Q* von Euler und Lifting gegen naiv (Mehrkosten der Vorberechnung ÷ Ersparnis je Anfrage)."""
    s = a["settings"]
    b = len(a["baeume"])
    e, li = schwelle(a, "euler"), schwelle(a, "lifting")
    pre = median([bb["pre"][s.zaehlweise]["euler"] / bb["pre"][s.zaehlweise]["naiv"] for bb in a["baeume"]])
    return (f"**Schwelle Q\\*** (Mehrkosten der Vorberechnung ÷ Ersparnis je Anfrage, in Anfragen), Median und Band über {baeume_text(b)}: "
            f"Euler gegen naiv {schwelle_text(e)}; Lifting gegen naiv {schwelle_text(li)}. "
            f"Die Vorberechnung der Euler-Tour mit Sparse Table kostet das {zahl(pre, 1)}-Fache der naiven ({s.zaehlweise}).")


# ---------------------------------------------------------------- Experiment: Die Anfrage ist der Abstand
def abstand_zeilen(form: str, n: int, seed: int, seed_anfrage: int) -> list[dict]:
    """Je Abstand d: Zugriffe je Anfrage der drei Verfahren auf einem Baum (t = 0) mit bis zu 1.000 Wegen ohne Umkehr der Länge d.

    d = 1 .. 8 (Pfad: 1 .. 32). Wege, die in einem Blatt enden, werden verworfen; gibt es weniger als `ABSTAND_MIN_WEGE`, ist der Abstand nicht gemessen (`gefunden` < Grenze, Werte None)."""
    par = B.erzeuge(form, n, SplitMix64(seed * C.SEED_FAKTOR))
    h = K.Hilfsfelder(par)
    d_max = C.ABSTAND_MAX_PFAD if C.FORM_SCHLUESSEL.get(form, form) == "pfad" else C.ABSTAND_MAX_ZUFALLSBAUM
    zeilen = []
    for d in range(1, d_max + 1):
        rng = SplitMix64(seed_anfrage * C.SEED_FAKTOR + 500 + d)
        paare, versuche = B.wegpaare(par, d, C.PAARE, C.ABSTAND_VERSUCHE * C.PAARE, rng)
        zeile = {"d": d, "gefunden": len(paare), "versuche": versuche, "naiv": None, "lifting": None, "euler": None, "naiv_ist_2_plus_d": None}
        if len(paare) >= C.ABSTAND_MIN_WEGE:
            k = K.paar_kosten(h, [p[0] for p in paare], [p[1] for p in paare])
            zeile.update({v: float(k[v].mean()) for v in C.VERFAHREN})
            zeile["naiv_ist_2_plus_d"] = bool((k["naiv"] == 2 + d).all())
        zeilen.append(zeile)
    return zeilen


def verdict_abstand(zeilen: list[dict], form: str) -> tuple[str, str]:
    """Aus den gemessenen Abständen: naiv = 2 + d (an allen gefundenen Wegen geprüft), Euler = 5; ab welchem d Euler (und Lifting) billiger ist als naiv."""
    gemessen = [z for z in zeilen if z["naiv"] is not None]
    if not gemessen:
        return "warning", f"Für die Baumform {form} wurden bei diesem n keine Wege der Längen 1 bis {zeilen[-1]['d']} gefunden: nichts gemessen."
    alle_genau = all(z["naiv_ist_2_plus_d"] for z in gemessen)
    euler_ab = next((z["d"] for z in gemessen if z["naiv"] > 5), None)
    gleich = [z["d"] for z in gemessen if z["naiv"] == 5]
    fehlend = [z["d"] for z in zeilen if z["naiv"] is None]
    lifting_ab = next((z["d"] for z in gemessen if z["lifting"] < z["naiv"]), None)
    teile = []
    teile.append(f"Das naive Hochlaufen kostet an allen gefundenen Wegen genau 2 + d Zugriffe (geprüft an {zahl(sum(z['gefunden'] for z in gemessen))} Wegen)" if alle_genau
                 else "Das naive Hochlaufen kostet nicht überall 2 + d (Widerspruch zur Rechenvorschrift: bitte melden)")
    teile.append("die Euler-Tour immer 5: " + ("gleich teuer wie naiv bei d = " + ", ".join(map(str, gleich)) + "; " if gleich else "")
                 + ("naiv ist erst ab d = " + str(euler_ab) + " teurer als die Euler-Tour" if euler_ab else "naiv ist in keinem gemessenen d teurer als die Euler-Tour"))
    teile.append("das Lifting ist im Mittel " + (f"ab d = {lifting_ab} billiger als naiv" if lifting_ab else "in keinem gemessenen d billiger als naiv (einzelne senkrechte Wege sind billiger)"))
    text = "; ".join(teile) + f". Baumform {form}, ein Baum, bis zu {zahl(C.PAARE)} Wege ohne Umkehr je d (Startknoten gleichverteilt, in einem Blatt endende Wege verworfen)."
    if fehlend:
        text += f" Nicht gemessen (weniger als {C.ABSTAND_MIN_WEGE} Wege gefunden): d = {', '.join(map(str, fehlend))}."
    return ("success" if alle_genau else "warning"), text


# ---------------------------------------------------------------- Experiment: Falle „O(1) heißt: immer am besten“
def pfad_mittel_naiv(n: int):
    """Exaktes Mittel der naiven Kosten im Pfad über alle n² geordneten Paare (mit u = v): 2 + (n² - 1) ÷ (3n), denn E|i - j| = (n² - 1) ÷ (3n)."""
    return 2 + (n * n - 1) / (3 * n)


def pfad_schwelle(n: int, zw: str):
    """Q* Euler gegen naiv im Pfad mit n Knoten, exakt aus Formeln (Mittel aller Paare)."""
    pre = K.vorberechnung(n, K.stufenzahl(n - 1), zw)
    return K.break_even(pre["euler"], 5.0, pre["naiv"], pfad_mittel_naiv(n))


def euler_je_knoten_zeilen(ns=(10**3, 10**4, 10**5, 10**6)) -> list[dict]:
    """Gezählte Vorberechnung der Euler-Tour + Sparse Table je Knoten (alle Zugriffe) für wachsendes n, dazu Q* im Pfad unter den drei Zählweisen."""
    return [{"n": n, "je_knoten": K.euler_je_knoten(n), **{zw: pfad_schwelle(n, zw) for zw in C.ZAEHLWEISEN}} for n in ns]


def zaehlweisen_schwellen(a: dict) -> dict:
    """Q* (Euler gegen naiv) je Zählweise für die Baumform der Seitenleiste: Median, Band, Zahl ohne Schwelle."""
    return {zw: schwelle(a, "euler", zw) for zw in C.ZAEHLWEISEN}


def verdict_falle(a: dict) -> tuple[str, str]:
    """Wie weit verschiebt die Zählweise Q* (Euler gegen naiv)? Regel vorab: Faktor über 2 heißt „nur Größenordnung“."""
    s = a["settings"]
    sw = zaehlweisen_schwellen(a)
    werte = {zw: x["median"] for zw, x in sw.items() if x["median"] is not None}
    if not werte:
        return "info", (f"Auf der Baumform {s.form} (n = {zahl(s.n)}) hat Euler gegen naiv unter keiner der drei Zählweisen eine Schwelle: das naive Hochlaufen kostet je Anfrage im Mittel "
                        f"höchstens 5 Zugriffe wie die Euler-Tour, die Vorberechnung kann sich nicht bezahlt machen. Die Zählweise ändert daran nichts.")
    lo_zw, hi_zw = min(werte, key=werte.get), max(werte, key=werte.get)
    faktor = werte[hi_zw] / werte[lo_zw]
    schluss = ("Nur die Größenordnung gilt." if faktor > ZAEHLWEISE_FAKTOR_GRENZE else f"Die Zählweise ändert Q* hier um weniger als den Faktor {zahl(ZAEHLWEISE_FAKTOR_GRENZE)}.")
    return "success" if faktor > ZAEHLWEISE_FAKTOR_GRENZE else "info", (
        f"Q* (Euler gegen naiv; {s.form}, n = {zahl(s.n)}, Median über {baeume_text(len(a['baeume']))}) liegt je nach Zählweise zwischen {zahl(werte[lo_zw])} ({lo_zw}) "
        f"und {zahl(werte[hi_zw])} ({hi_zw}), Faktor {zahl(faktor, 2)}. {schluss}")


# ---------------------------------------------------------------- Experiment: Zugriffe sind keine Zeit (eingefroren)
def zeit_zeilen(form: str) -> list[dict]:
    return [z for z in lade_tabellen()["zeit"]["zeilen"] if z["form"] == form]


def zeit_prognose_zaehlung() -> tuple[int, int]:
    """In wie vielen der Zellen (Form, n) liegt Q* nach Zeit im Band um Q* nach Zugriffen (Euler gegen naiv), oder beide „nie“? (k, m)"""
    lo, hi = lade_tabellen()["zeit"]["prognose_band"]
    zeilen = lade_tabellen()["zeit"]["zeilen"]
    k = 0
    for z in zeilen:
        qz, qt = z["q_zugriffe"]["median"], z["q_zeit"]["euler"]
        if qz is None:
            k += qt is None
        elif qt is not None and lo <= qt / qz <= hi:
            k += 1
    return k, len(zeilen)


def q_text(q) -> str:
    return "nie" if q is None else zahl(q)


def verdict_zeit(form: str) -> tuple[str, str]:
    """Nach Zugriffen lohnt Euler gegen naiv ab q1 Anfragen, nach der Wanduhr ab q2 (bzw. nie): je n der eingefrorenen Tabelle, für die Baumform der Seitenleiste."""
    zeilen = zeit_zeilen(form)
    k, m = zeit_prognose_zaehlung()
    teile = []
    for z in zeilen:
        qz = z["q_zugriffe"]
        zug = q_text(qz["median"]) + (f" (in {qz['nie']} von {z['baeume']} Bäumen nie)" if qz["nie"] and qz["median"] is not None else "")
        teile.append(f"n = {zahl(z['n'])}: nach Zugriffen ab {zug} Anfragen, nach der Wanduhr {('ab ' + zahl(z['q_zeit']['euler']) + ' Anfragen') if z['q_zeit']['euler'] is not None else 'nie'}")
    z0 = zeilen[0] if zeilen else None
    umfang = (f"Beobachtung: {z0['baeume']} Bäume bei n = 10.000 und {zeilen[-1]['baeume']} bei n = 100.000, je {zahl(z0['paare'])} bzw. {zahl(zeilen[-1]['paare'])} Paare, mehrere Wiederholungen, reines Python, ein Rechner."
              if z0 else "")
    text = (f"Euler gegen naiv, {form}: " + "; ".join(teile) + f". Über alle {m} Zellen (7 Baumformen, n = 10.000 und 100.000) liegt Q* nach Zeit in {k} im Band "
            f"{zahl(lade_tabellen()['zeit']['prognose_band'][0], 1)} bis {zahl(lade_tabellen()['zeit']['prognose_band'][1], 0)} um Q* nach Zugriffen (oder beide „nie“), in {m - k} nicht. {umfang}")
    return "info", text


# ---------------------------------------------------------------- Band über 30 Bäume (eingefroren)
def band_zeilen() -> list[dict]:
    return lade_tabellen()["band"]["zeilen"]


def band_text(q: dict) -> str:
    """Median (Minimum bis Maximum) einer Verteilung [Minimum, 5 %, Median, 95 %, Maximum]; „nie (in k von 30 Bäumen)“ ohne Schwelle."""
    if q["verteilung"] is None:
        return f"nie (in {q['nie']} von 30 Bäumen)"
    lo, _, med, _, hi = q["verteilung"]
    return f"{zahl(med)} ({zahl(lo)} bis {zahl(hi)})" + (f"; in {q['nie']} von 30 Bäumen nie" if q["nie"] else "")


def band_markdown_zeilen() -> list[str]:
    """Zeilen der README-Tabelle „Streuung der Schwelle Q*“ aus der eingefrorenen Tabelle (der Test prüft, dass sie in der README stehen)."""
    zeilen = []
    for z in band_zeilen():
        q5, q95 = (None, None) if z["q_euler_alle"]["verteilung"] is None else (z["q_euler_alle"]["verteilung"][1], z["q_euler_alle"]["verteilung"][3])
        zeilen.append(f"| {z['form']} | {zahl(z['n'])} | {band_text(z['q_euler_alle'])} | {'–' if q5 is None else zahl(q5) + ' bis ' + zahl(q95)} | {band_text(z['q_lifting_alle'])} |")
    return zeilen


# ---------------------------------------------------------------- Brücke: Bereichsminimum
def verdict_bereich(br: dict) -> tuple[str, str]:
    """Stimmt die LCA im Kartesischen Baum für alle Bereiche des Feldes mit dem Minimum überein (Kern gegen Aufzählung)?"""
    n = len(br["feld"])
    gleich = br["lca"] == br["minimum"]
    if br["stimmt"] == br["gesamt"]:
        return "success", (f"Für alle {zahl(br['gesamt'])} Bereiche des Feldes mit {n} Positionen stimmt die LCA im Kartesischen Baum (Kern: Euler-Tour + Sparse Table) mit der Position des kleinsten Werts überein. "
                           f"Gewählter Bereich {br['i']} bis {br['j']}: LCA an Position {br['lca']}, kleinster Wert an Position {br['minimum']}" + (" (gleich)." if gleich else " (verschieden: Widerspruch, bitte melden)."))
    return "warning", f"Nur {zahl(br['stimmt'])} von {zahl(br['gesamt'])} Bereichen stimmen überein: Widerspruch zur Eigenschaft des Kartesischen Baums, bitte melden."


# ---------------------------------------------------------------- Tabellen (Textzellen) der Experimente
def abstand_tabelle(zeilen: list[dict]) -> list[dict]:
    return [{"Abstand d": z["d"], "Wege": zahl(z["gefunden"]), "naiv": "nicht gemessen" if z["naiv"] is None else zahl(z["naiv"], 2),
             "Lifting": "nicht gemessen" if z["naiv"] is None else zahl(z["lifting"], 2), "Euler + Sparse": "nicht gemessen" if z["naiv"] is None else zahl(z["euler"], 2)} for z in zeilen]


def falle_tabelle(a: dict) -> list[dict]:
    """Q* (Euler und Lifting gegen naiv) je Zählweise für die Baumform und n der Seitenleiste."""
    zeilen = []
    for zw in C.ZAEHLWEISEN:
        pre = a["baeume"][0]["pre"][zw]
        zeilen.append({"Zählweise": zw, "Vorberechnung naiv": zahl(pre["naiv"]), "Vorberechnung Lifting": zahl(median([b["pre"][zw]["lifting"] for b in a["baeume"]])),
                       "Vorberechnung Euler": zahl(pre["euler"]), "Q* Lifting gegen naiv": schwelle_text(schwelle(a, "lifting", zw)), "Q* Euler gegen naiv": schwelle_text(schwelle(a, "euler", zw))})
    return zeilen


def pfad_tabelle() -> list[dict]:
    """Pfad, exakt aus den Formeln (Mittel über alle n² geordneten Paare): Euler-Vorberechnung je Knoten und Q* je Zählweise."""
    return [{"n": zahl(z["n"]), "Vorberechnung Euler je Knoten": zahl(z["je_knoten"], 1), **{f"Q* ({zw})": zahl(z[zw], 1) for zw in C.ZAEHLWEISEN}} for z in euler_je_knoten_zeilen()]


def zeit_tabelle(form: str) -> list[dict]:
    """Wanduhr je n und Verfahren: Vorberechnung in Millisekunden und Anfrage in Mikrosekunden (Median, Minimum bis Maximum), eingefroren."""
    zeilen = []
    for z in zeit_zeilen(form):
        for v in C.VERFAHREN:
            pre, q = z[v]["pre_s"], z[v]["q_us"]
            zeilen.append({"n": zahl(z["n"]), "Verfahren": C.VERFAHREN_NAME[v], "Vorberechnung in ms": f"{zahl(pre[1] * 1e3, 1)} ({zahl(pre[0] * 1e3, 1)} bis {zahl(pre[2] * 1e3, 1)})",
                           "Anfrage in µs": f"{zahl(q[1], 2)} ({zahl(q[0], 2)} bis {zahl(q[2], 2)})"})
    return zeilen


def zeit_schwellen_tabelle(form: str) -> list[dict]:
    zeilen = []
    for z in zeit_zeilen(form):
        qz = z["q_zugriffe"]
        zeilen.append({"n": zahl(z["n"]), "Bäume": z["baeume"], "Paare je Baum": zahl(z["paare"]), "Wiederholungen": z["wiederholungen"],
                       "Q* nach Zugriffen (Euler gegen naiv)": q_text(qz["median"]) + (f" (in {qz['nie']} von {z['baeume']} Bäumen nie)" if qz["nie"] and qz["median"] is not None else ""),
                       "Q* nach der Wanduhr (Euler gegen naiv)": q_text(z["q_zeit"]["euler"]), "Q* nach der Wanduhr (Lifting gegen naiv)": q_text(z["q_zeit"]["lifting"])})
    return zeilen


# ---------------------------------------------------------------- Beispiel „So funktioniert“ (festes Organigramm)
def beispiel(par, u: int, v: int) -> dict:
    """Die drei Verfahren auf dem Beispielbaum: Antwort, Vorberechnung und Zugriffe der Anfrage (u, v), dazu Euler-Folge und erstes Auftreten."""
    n = len(par)
    out = {"verfahren": {}}
    zs = {name: V.Zaehler() for name in C.VERFAHREN}
    strukturen = {"naiv": V.naiv_aufbauen(par, zs["naiv"]), "lifting": V.lifting_aufbauen(par, zs["lifting"]), "euler": V.euler_aufbauen(par, zs["euler"])}
    pre = {name: zs[name].summe for name in C.VERFAHREN}
    funktionen = {"naiv": V.naiv_anfrage, "lifting": V.lifting_anfrage, "euler": V.euler_anfrage}
    for name in C.VERFAHREN:
        z = V.Zaehler()
        antwort = funktionen[name](strukturen[name], u, v, z)
        out["verfahren"][name] = {"antwort": antwort, "kosten": z.summe, "pre": pre[name]}
    S = strukturen["euler"]
    out["euler_folge"] = [k % n for k in S["tab"][0]]
    out["first"] = list(S["first"])
    out["stufen"] = [len(t) for t in S["tab"]]
    out["L"] = strukturen["lifting"]["L"]
    out["dep"] = list(strukturen["lifting"]["dep"])
    return out
