"""Gemeinsame Vorgesetzte finden: LCA-Anfragen mit und ohne Vorberechnung - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Alle Daten sind erfunden. Aufbau nach DEMO-PLAYBOOK §2: fester Kopf, Schnellstart in der Seitenleiste, Experimente mit Verdikt, Grenzen, Formeln.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)

import modul_frisch

modul_frisch.aktualisieren(__file__)  # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import random

import streamlit as st

import lca_bereich as BE
import lca_constants as C
import lca_evaluation as EV
import lca_visualization as V
from lca_layout import dunkles_design, kopf_css
from lca_presets import (
    aktives_preset,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)  # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Gemeinsame Vorgesetzte finden – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _analysis(settings):
    return EV.analyse(settings)


@st.cache_data(show_spinner=False)
def _abstand(form, n, seed, seed_anfrage):
    return EV.abstand_zeilen(form, n, seed, seed_anfrage)


@st.cache_data(show_spinner=False)
def _beispiel(u, v):
    return EV.beispiel(C.BEISPIEL_PAR, u, v)


@st.cache_data(show_spinner=False)
def _bereich(feld_n, feld_seed, i, laenge):
    feld = BE.feld_wuerfeln(feld_n, feld_seed)
    i = min(i, feld_n - 1)
    j = min(i + laenge - 1, feld_n - 1)
    pruefung = BE.bereichs_pruefung(feld)
    lca, minimum = BE.lca_im_baum(feld, i, j)
    return {"feld": feld, "i": i, "j": j, "lca": lca, "minimum": minimum, "par_pos": pruefung["par_pos"], "gesamt": pruefung["gesamt"], "stimmt": pruefung["stimmt"]}


def _neues_feld():
    st.session_state["feld_seed"] = random.randint(0, C.SEED_MAX)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in lca_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🏢 Gemeinsame Vorgesetzte finden: LCA-Anfragen mit und ohne Vorberechnung")
st.markdown(
    """
In einem **Organigramm** (ein Baum mit Wurzel 0, jede Stelle außer der Spitze hat genau eine Vorgesetzte) fragt man oft: **Wer ist die erste gemeinsame Vorgesetzte von *u* und *v*?** Das ist die **LCA-Anfrage**
(*lowest common ancestor*, tiefster gemeinsamer Vorfahr). Die Demo vergleicht drei Verfahren: das **naive Hochlaufen** (keine Vorberechnung, eine Anfrage kostet den Abstand),
**Binary Lifting** (Sprungtabelle, eine Anfrage kostet etwa den Logarithmus der Tiefe) und die **Euler-Tour des Baums mit Sparse Table** (aufwendige Vorberechnung, danach immer 5 Zugriffe je Anfrage).
Gezählt werden **Feldzugriffe** (Lesen oder Schreiben eines Eintrags in einem Hilfsfeld), **die Vorberechnung mitgezählt**.
Die Kernfrage: **Ab wie vielen Anfragen *Q* zahlt sich das Vorrechnen aus (Schwelle *Q\\**)?** Und: Sagt die Zahl der Zugriffe voraus, was die Uhr misst?

Alle Daten sind erfunden; Anwendungsbeispiel ist ein erfundenes Organigramm. Bäume sind **beschriftete Bäume mit Wurzel 0** (Zählweise je Baumform in der Seitenleiste), keine Aussage über echte Organisationen
und keine Beratung. Weiter unten: die **🔬 Experimente** (Abstand, „O(1) heißt nicht: immer am besten“, Zugriffe sind keine Zeit, Bereichsminimum), **🚧 Wo die Annahmen enden**,
**⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gemeinsame-vorgesetzte-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Stellen Sie sich vor, Sie sollen für zwei beliebige Stellen eines Organigramms sagen, wer die erste gemeinsame Vorgesetzte ist. **Ohne Vorbereitung** gehen Sie bei beiden die Kette nach oben, bis sich die Wege treffen. Das ist schnell, solange die Wege kurz sind, und mühsam bei langen Ketten. **Mit Vorbereitung** legen Sie vorher Tabellen an, die jede Frage mit wenigen Blicken beantworten, aber selbst Arbeit kosten. Lohnend ist das erst, wenn genug Fragen kommen: bei langen Ketten schon früh, bei kurzen Wegen spät oder nie. Gezählt werden dabei Zugriffe auf Listen, keine Sekunden.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/gemeinsame-vorgesetzte-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die LCA-Anfrage", expanded=True):
    st.markdown(
        """
1. **Naives Hochlaufen.** Vorberechnung: die **Tiefe** jeder Stelle (Abstand zur Wurzel), 3(*n* − 1) Zugriffe. Anfrage (*u*, *v*): die tiefere Stelle so lange zum Elternknoten schieben, bis beide gleich tief sind,
   dann beide gemeinsam, bis sie zusammentreffen. Kosten genau **2 + Abstand(*u*, *v*)** Zugriffe.
2. **Binary Lifting.** Eine **Sprungtabelle** *up[k][v]* = der Vorfahr, der 2^*k* Stufen über *v* liegt (die Wurzel zeigt auf sich selbst); *L* Stufen, *L* = Bitlänge der größten Tiefe. Eine Anfrage hebt erst die tiefere Stelle um den
   Tiefenunterschied (ein Sprung je gesetztem Bit), dann beide so weit wie möglich, ohne zusammenzutreffen; Kosten 2 + (Zahl der Einsen im Tiefenunterschied) + (falls keine Stelle Vorgesetzte der anderen ist) 2*L* + 1.
3. **Euler-Tour des Baums + Sparse Table.** Die **Euler-Tour des Baums** läuft den Baum in Tiefensuche ab und schreibt jede Stelle bei jedem Besuch auf (2*n* − 1 Einträge). Zwischen dem ersten Auftreten von *u* und dem von *v* steht die
   gemeinsame Vorgesetzte als **Eintrag kleinster Tiefe**. Die **Sparse Table** speichert die Minima aller Bereiche der Länge 2^*k*; ein Bereich wird aus zwei überlappenden Teilen zusammengesetzt: **immer 5 Zugriffe** je Anfrage
   (durch den Bau festgelegt: *first[u]*, *first[v]*, Logarithmustabelle, zwei Tabelleneinträge). Die Vorberechnung wächst mit *n* log *n*.
4. **Gesamtkosten und Schwelle.** Gesamtkosten(*Q*) = Vorberechnung + *Q* · Zugriffe je Anfrage (Mittel über 1.000 gleichverteilte Paare je Baum). Die Schwelle *Q\\** = Mehrkosten der Vorberechnung ÷ Ersparnis je Anfrage gegenüber dem naiven Verfahren.
   **Gezählt wird in Feldzugriffen**; lokale Variablen, der Rekursionsstapel und das Verzeichnis der Tabellenstufen zählen nicht. Die **Zählweise** (Seitenleiste) verschiebt *Q\\** um einen Faktor, der im Experiment „Falle“ gemessen wird.
5. **Heavy-Light-Zerlegung (nur als Absatz, kein viertes Verfahren).** Jede Stelle bekommt als „schwerstes Kind“ das Kind mit dem größten Teilbaum; so zerfällt der Baum in Ketten, und ein Wurzelweg kreuzt höchstens ⌊log₂ *n*⌋ leichte Kanten.
   Gemessen mit einer Test-Referenz: im Pfad kostet jede Anfrage genau 4 Zugriffe; im vollständigen Binärbaum mit 511 Knoten kostet sie über alle 261.121 Paare im Mittel 28,188 Zugriffe, das naive Hochlaufen 14,094 (genau die Hälfte), die Euler-Tour 5.
   Die Zerlegung selbst zeigt die Demo „baum-zentrum-demo“ (Reiter „Zerlegen“); hier gibt es sie nur als Zahl.
6. **Weitere Verfahren aus der Literatur (nicht gebaut).** Die Euler-Tour mit Sparse Table braucht *O*(*n* log *n*) Vorberechnung. Zerlegt man die Euler-Folge zusätzlich in Blöcke, reicht **lineare Vorberechnung** bei konstanter
   Anfragezeit (Bender u. a. 2005, Abschnitt 2.4: eine sequentielle Fassung des Verfahrens von Berkman und Vishkin). Sind alle Anfragen im Voraus bekannt, spricht man vom **Offline-Fall**; ihn hat schon Tarjan untersucht
   (zitiert nach Bender u. a.).
        """
    )
    st.markdown("**Beispiel: ein erfundenes Organigramm mit 11 Stellen.** Wählen Sie zwei Stellen; die drei Verfahren antworten, die Zugriffe sind gezählt.")
    bc1, bc2 = st.columns(2)
    bsp_u = bc1.selectbox("Stelle u", list(range(len(C.BEISPIEL_PAR))), index=7, key="bsp_u", format_func=lambda i: f"{i}: {C.BEISPIEL_NAMEN[i]}")
    bsp_v = bc2.selectbox("Stelle v", list(range(len(C.BEISPIEL_PAR))), index=5, key="bsp_v", format_func=lambda i: f"{i}: {C.BEISPIEL_NAMEN[i]}")
    bsp = _beispiel(int(bsp_u), int(bsp_v))
    antwort = bsp["verfahren"]["naiv"]["antwort"]
    markiert = {int(bsp_u): (C.COLOR_NAIV, "white"), int(bsp_v): (C.COLOR_NAIV, "white"), antwort: (C.COLOR_EULER, "white")}
    fig = V.build_baum(list(C.BEISPIEL_PAR), [f"{i}: {C.BEISPIEL_NAMEN[i]} (Tiefe {bsp['dep'][i]})" for i in range(len(C.BEISPIEL_PAR))], markiert=markiert)
    st.plotly_chart(fig, width="stretch", key="beispiel_chart")
    st.caption("Blau: die beiden gewählten Stellen, grün: die erste gemeinsame Vorgesetzte (bei Vorgesetzte-und-Untergebene ist sie eine der beiden). Wurzel 0 oben, Tiefe senkrecht.")
    st.dataframe(
        [{"Verfahren": C.VERFAHREN_NAME[v], "Antwort": f"{d['antwort']}: {C.BEISPIEL_NAMEN[d['antwort']]}", "Vorberechnung (Zugriffe)": d["pre"], "Anfrage (Zugriffe)": d["kosten"]} for v, d in bsp["verfahren"].items()],
        hide_index=True, width="stretch",
    )
    fu, fv = sorted((bsp["first"][int(bsp_u)], bsp["first"][int(bsp_v)]))
    folge = bsp["euler_folge"]
    st.markdown(
        f"Euler-Tour des Baums (21 Einträge, Nummern der Stellen): `{' '.join(map(str, folge))}`. Erstes Auftreten von *u* an Position {bsp['first'][int(bsp_u)]}, von *v* an Position {bsp['first'][int(bsp_v)]}; "
        f"der Bereich dazwischen ist `{' '.join(map(str, folge[fu:fv + 1]))}`, sein Eintrag kleinster Tiefe ist die Antwort **{antwort}**. Die Sparse Table hat {len(bsp['stufen'])} Stufen mit den Längen "
        f"{', '.join(map(str, bsp['stufen']))} (zusammen {sum(bsp['stufen'])} Einträge); Binary Lifting hat *L* = {bsp['L']} Stufen."
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Baum**")
    form = st.selectbox(
        "Baumform", C.FORMEN, key="form_select",
        help="\n\n".join(f"{f}: {C.FORM_HILFE[f]}" for f in C.FORMEN) + "\n\nBäume sind beschriftet (Wurzel 0, Eltern vor Kindern); „gleichverteilt“ heißt: jeder der n^(n−2) beschrifteten Bäume gleich wahrscheinlich.",
    )
    n = st.select_slider("Knoten n", options=C.N_OPTIONEN, key="n_select", format_func=EV.zahl, help="Zahl der Stellen. Live bis 10.000 (je Baum werden 1.000 Paare ausgewertet); größere Bäume (100.000) nur in den eingefrorenen Tabellen.")
    baeume = st.slider("Zahl der Bäume", *bounds("baeume_slider"), key="baeume_slider",
                       help="Wie viele Bäume derselben Form (Zufalls-Seed · 1000 + t) ausgewertet werden; die Ergebnisse zeigen Median und Band über die Bäume. Feste Formen (Pfad, Binärbaum, 8-när) ändern sich zwischen den Bäumen nicht, nur die Anfragepaare.")
    seed = st.number_input("Zufalls-Seed der Bäume", *bounds("seed_input"), key="seed_input", step=1, help="Baum t hat den Zufalls-Seed Seed · 1000 + t; die Anfragepaare haben einen eigenen Zufalls-Seed.")
    seed_anfrage = st.number_input("Zufalls-Seed der Anfragen", *bounds("seed_anfrage_input"), key="seed_anfrage_input", step=1,
                                   help="Legt die 1.000 gleichverteilten Paare (u, v) je Baum fest (mit Zurücklegen, u = v möglich), getrennt vom Baum.")
    st.button("🎲 Neue Bäume würfeln", width="stretch", on_click=randomize_seed)
    st.markdown("**Anfragen und Zählung**")
    q = st.select_slider("Zahl der Anfragen Q", options=C.Q_OPTIONEN, key="q_select", format_func=EV.zahl,
                         help="Rechengröße: die App rechnet Gesamtkosten = Vorberechnung + Q · Zugriffe je Anfrage; sie führt nicht Q Anfragen aus.")
    zaehlweise = st.selectbox("Zählweise der Vorberechnung", C.ZAEHLWEISEN, key="zaehl_select", help="\n\n".join(f"{z}: {C.ZAEHL_HILFE[z]}" for z in C.ZAEHLWEISEN))

sync_query_params({"form_select": form, "n_select": int(n), "q_select": int(q), "baeume_slider": int(baeume), "zaehl_select": zaehlweise, "seed_input": int(seed), "seed_anfrage_input": int(seed_anfrage)})

akt = aktives_preset()
if akt in C.PRESET_ZIEL:
    st.caption(f"Schnellstart „{akt}“: {C.PRESET_ZIEL[akt]}")

settings = EV.Settings(form, int(n), int(q), int(seed), int(seed_anfrage), int(baeume), zaehlweise)
a = _analysis(settings)
b_text = EV.baeume_text(len(a["baeume"]))

# --- Hauptansicht --------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Wann lohnt sich das Vorrechnen?")
med = EV.median_gesamt(a, settings.q)
zeilen = EV.uebersicht_zeilen(a)
cols = st.columns(3)
for col, z in zip(cols, zeilen):
    col.metric(f"Gesamtkosten {C.VERFAHREN_KURZ[z['verfahren']]} bei Q = {EV.zahl(settings.q)}", EV.zahl(med[z["verfahren"]]),
               delta=f"Vorberechnung {EV.zahl(z['pre'])}, je Anfrage {EV.zahl(z['mean'], 1)}", delta_color="off")
st.plotly_chart(V.build_gesamtkosten(a, settings.q), width="stretch", key="main_chart")
st.caption(f"Gesamtkosten in Feldzugriffen ({zaehlweise}) gegen die Zahl der Anfragen Q, beide Achsen logarithmisch; Linie: Median über {b_text}, Fläche: Minimum bis Maximum. Gestrichelt: Q der Seitenleiste. "
           f"Baumform {form} mit n = {EV.zahl(settings.n)} ({C.FORM_ZAEHLUNG[form]}).")
st.dataframe(
    [{"Verfahren": C.VERFAHREN_NAME[z["verfahren"]], "Vorberechnung (Zugriffe)": EV.zahl(z["pre"]),
      "Zugriffe je Anfrage (Median, Band über die Bäume)": f"{EV.zahl(z['mean'], 2)} ({EV.zahl(z['lo'], 2)} bis {EV.zahl(z['hi'], 2)})",
      "Q* gegen naiv": "–" if z["schwelle"] is None else EV.schwelle_text(z["schwelle"])} for z in zeilen],
    hide_index=True, width="stretch",
)
st.caption(f"Zugriffe je Anfrage: Mittel über {EV.zahl(C.PAARE)} gleichverteilte Paare je Baum (mit Zurücklegen, u = v möglich); Standardfehler des Mittels im ersten Baum: naiv {EV.zahl(a['baeume'][0]['se']['naiv'], 2)}, "
           f"Lifting {EV.zahl(a['baeume'][0]['se']['lifting'], 2)}, Euler {EV.zahl(a['baeume'][0]['se']['euler'], 2)}.")

st.markdown("## ❓ Kernfrage: Ab wie vielen Anfragen lohnt sich das Vorrechnen?")
kind, text = EV.verdict_wann(a)
getattr(st, kind)(text)
st.markdown(EV.verdict_kernfrage_text(a))

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment: Die Anfrage kostet den Abstand")
st.caption(f"Baum t = 0 der Seitenleiste ({form}, n = {EV.zahl(settings.n)}), je Abstand d bis zu {EV.zahl(C.PAARE)} Paare (u, v) mit genau diesem Abstand, erzeugt durch Wege ohne Umkehr von einem gleichverteilt gezogenen Startknoten. "
           f"Wege, die in einem Blatt enden, werden verworfen, deshalb sind die Startknoten langer Wege nicht gleichverteilt. In Zufallsbäumen nur bis d = {C.ABSTAND_MAX_ZUFALLSBAUM}, im Pfad bis d = {C.ABSTAND_MAX_PFAD}.")
abstand = _abstand(form, settings.n, settings.seed, settings.seed_anfrage)
st.plotly_chart(V.build_abstand(abstand), width="stretch", key="abstand_chart")
st.dataframe(EV.abstand_tabelle(abstand), hide_index=True, width="stretch")
kind, text = EV.verdict_abstand(abstand, form)
getattr(st, kind)(text)

st.markdown("---")

st.subheader("🔬 Experiment: Falle „O(1) heißt nicht: immer am besten“")
st.caption("Die Euler-Tour beantwortet jede Anfrage mit 5 Zugriffen, aber ihre Vorberechnung kostet je Knoten mehr, je größer der Baum ist. Wann sich das lohnt, hängt an der **Zählweise** der Vorberechnung und an der Baumform.")
st.markdown(f"**Baumform und n der Seitenleiste ({form}, n = {EV.zahl(settings.n)}), Median und Band über {b_text}:**")
st.dataframe(EV.falle_tabelle(a), hide_index=True, width="stretch")
kind, text = EV.verdict_falle(a)
getattr(st, kind)(text)
st.markdown("**Pfad, exakt aus den Formeln** (Mittel über alle n² geordneten Paare, u = v eingeschlossen; Q* Euler gegen naiv):")
st.dataframe(EV.pfad_tabelle(), hide_index=True, width="stretch")
st.plotly_chart(V.build_je_knoten(EV.euler_je_knoten_zeilen()), width="stretch", key="je_knoten_chart")
st.caption("Vorberechnung der Euler-Tour mit Sparse Table je Knoten (alle Zugriffe, gezählt nach der Rechenvorschrift des Kerns): sie wächst mit log n, weil über der Folge aus m = 2n − 1 Einträgen ⌊log₂ m⌋ Stufen liegen "
           "(Stufe k hat m − 2^k + 1 Einträge).")

st.markdown("---")

st.subheader("🔬 Experiment: Zugriffe sind keine Zeit")
st.caption("Dieselben drei Verfahren in gewöhnlichem Python ohne Zähler, auf einem Rechner gemessen (eingefroren in `lca_tables.json`, Erzeuger `tools/lca_make_tables.py`). Die Zeiten hängen von Rechner, Python-Version und Auslastung ab: "
           "sie sind eine **Beobachtung**, keine Konstante, und stehen getrennt von den gezählten Zugriffen. Baumform wie in der Seitenleiste.")
zeit_zeilen = EV.zeit_zeilen(form)
st.plotly_chart(V.build_zeit(zeit_zeilen), width="stretch", key="zeit_chart")
st.dataframe(EV.zeit_tabelle(form), hide_index=True, width="stretch")
st.dataframe(EV.zeit_schwellen_tabelle(form), hide_index=True, width="stretch")
kind, text = EV.verdict_zeit(form)
getattr(st, kind)(text)

st.markdown("---")

st.subheader("🔬 Brücke: Bereichsminimum und Kartesischer Baum")
st.caption("Ein Feld aus lauter verschiedenen Werten wird zu einem **Kartesischen Baum** (kleinster Wert an der Wurzel, Reihenfolge der Positionen bleibt von links nach rechts). Dann ist die LCA zweier Positionen genau die Position des kleinsten Werts dazwischen: "
           "ein Bereichsminimum ist eine LCA-Anfrage. Hier mit dem Kern (Euler-Tour + Sparse Table) für alle Bereiche geprüft; die Zahl der Positionen ist klein, damit der Baum zu sehen ist.")
fc1, fc2, fc3, fc4 = st.columns([1, 1, 1, 1])
feld_n = fc1.slider("Positionen im Feld", C.FELD_MIN, C.FELD_MAX, C.DEFAULT_FELD_N, key="feld_n")
feld_seed = fc2.number_input("Zufalls-Seed des Feldes", 0, C.SEED_MAX, 3, key="feld_seed", step=1)
feld_i = fc3.slider("Anfang des Bereichs", 0, C.FELD_MAX - 1, 2, key="feld_i", help="Wird auf die letzte Position begrenzt, wenn das Feld kürzer ist.")
feld_len = fc4.slider("Länge des Bereichs", 1, C.FELD_MAX, 5, key="feld_len", help="Wird am Feldende abgeschnitten.")
st.button("🎲 Neues Feld würfeln", on_click=_neues_feld)
br = _bereich(int(feld_n), int(feld_seed), int(feld_i), int(feld_len))
st.plotly_chart(V.build_feld(br["feld"], br["i"], br["j"], br["minimum"]), width="stretch", key="feld_chart")
par_b, nummer_b = BE.in_breitenordnung(br["par_pos"])
hover_b = [f"Position {p}, Wert {br['feld'][p]}" for p in sorted(range(len(par_b)), key=lambda p: nummer_b[p])]
text_b = [str(br["feld"][p]) for p in sorted(range(len(par_b)), key=lambda p: nummer_b[p])]
markiert_b = {nummer_b[br["i"]]: (C.COLOR_NAIV, "white"), nummer_b[br["j"]]: (C.COLOR_NAIV, "white"), nummer_b[br["lca"]]: (C.COLOR_EULER, "white")}
st.plotly_chart(V.build_baum(par_b, hover_b, markiert=markiert_b, beschriftung=text_b), width="stretch", key="kartes_chart")
st.caption("Kartesischer Baum des Feldes; Beschriftung: der Wert an der Position. Blau: die Enden des Bereichs, grün: ihre LCA.")
kind, text = EV.verdict_bereich(br)
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Der Baum ändert sich nicht.** | Fügt man Stellen hinzu oder hängt Teilbäume um, sind Tiefen, Sprungtabelle und Euler-Tour veraltet; die Demo baut sie neu. Verfahren für sich ändernde Bäume gibt es (Cole und Hariharan, zitiert nach Bender u. a. 2005), die Demo baut sie nicht. | – |
| **Die Anfragepaare sind gleichverteilt.** | Liegen die Anfragen nahe beieinander, ist das naive Hochlaufen je Anfrage billiger als die Euler-Tour: bei Abstand 1 und 2 kostet es 3 und 4 Zugriffe gegen 5 (Experiment „Abstand“). Gegen das Lifting gilt das nicht durchweg (im Pfad kostet das Lifting bei Abstand 2 nur 3). Die Schwelle Q* gilt nur für die gezogene Paarverteilung. | – |
| **Zugriffe zählen, nicht Sekunden.** | Python rechnet auf einem Rechner anders als gezählt; im Experiment „Zugriffe sind keine Zeit“ weicht die Schwelle nach der Uhr von der nach Zugriffen ab, in einigen Zellen gibt es nach der Uhr keine. | – |
| **Die Euler-Tour kostet 5 Zugriffe.** | Das gilt durch den Bau der Anfrage (zwei Positionen, ein Logarithmus, zwei Tabelleneinträge), nicht durch Messung; die Vorberechnung wächst mit *n* log *n*; mit der Blocktechnik wird sie linear (Bender u. a. 2005, Abschnitt 2.4; hier nicht gebaut). | – |
| **Sieben Baumformen sind erfundene Fälle.** | Die Zahlen gelten für diese Formen und Größen (n bis 10.000 live, 100.000 eingefroren) und das Band über die gezogenen Bäume, nicht für echte Organigramme. | – |
| **Eine Zählweise der Vorberechnung gilt.** | Je nach Zählweise (alle Zugriffe, Faustregel, nur Schreibzugriffe) liegt Q* im Standardfall um den Faktor 2,86 auseinander; nur die Größenordnung ist belastbar. | – |
"""
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
* **Zähleinheit.** Ein Feldzugriff ist das Lesen oder Schreiben eines Eintrags in einem Hilfsfeld (Tiefen, Elternzeiger, Sprungtabelle, Kinderstruktur, Euler-Folge, Sparse Table, Logarithmustabelle). Lokale Variablen,
  der Stapel der Tiefensuche und das Verzeichnis der Tabellenstufen zählen nicht. Das Elternfeld ist Eingabe: sein Lesen zählt (in der Vorberechnung und in der Anfrage), sein Anlegen nicht.
* **Drei Zählweisen der Vorberechnung** (Seitenleiste): *alle Zugriffe* (die gezählte Vorberechnung des Kerns), *Faustregel* (Tabelleneinträge je 3 Zugriffe, ohne Kinderstruktur und ohne das Lesen der Tiefen in der Euler-Tour),
  *nur Schreibzugriffe* (ein Maß für den Platz). Die Anfrage zählt immer alle Zugriffe.
* **Zählung der Bäume.** „Zufallsbaum“ meint nie eine Form allein: **gleichverteilt** heißt beschriftet, jeder der n^(n−2) Bäume gleich wahrscheinlich (Prüfer-Folge), dann in Breitenordnung von 0 aus umnummeriert;
  **rekursiv** heißt, Knoten *i* hängt an einem gleichverteilt gezogenen früheren Knoten (beschriftet, Wurzel 0); **pfadnah** und **sternnah** hängen mit Wahrscheinlichkeit 0,9 an den vorigen Knoten bzw. an die Wurzel.
  Höhen sind je nach Form sehr verschieden (gleichverteilt: lang und dünn; rekursiv: flach), deshalb gilt jede Aussage nur für die genannte Form.
* **Band statt Einzelwert.** Q* streut zwischen Bäumen derselben Form; die App zeigt Median und Band über die gezogenen Bäume und gibt die Zahl der Bäume an. Eine Aussage über „den“ Zufallsbaum gibt es nicht.
* **Abstandsexperiment.** Wege ohne Umkehr von gleichverteilten Startknoten: Startknoten, von denen aus lange Wege möglich sind, werden häufiger gezogen. Im Pfad kostet das Lifting 2 + (Zahl der Einsen in d), also zwischen 3 und 7 Zugriffe für d bis 32; die Zahl springt mit d.
* **Zeiten.** Die Wanduhr-Tabelle ist eingefroren (ein Rechner, Windows, Python 3.14, mit paralleler Last anderer Prozesse), mit mehreren Wiederholungen und wenigen Bäumen je Zelle: Minimum, Median und Maximum werden gezeigt, die Q* aus Medianen sind **eine Beobachtung**.
* **Heavy-Light, Offline-Verfahren, Blockvariante:** nur als Absatz; Offline-Verfahren und Blockvariante sind nicht gebaut und nicht gemessen.
        """
    )

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/gemeinsame-vorgesetzte-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben ist ein Baum mit Wurzel und Elternfeld, gefragt wird für viele Paare von Knoten nach dem tiefsten gemeinsamen Vorfahren. Gesucht ist die Zahl der Anfragen, ab der sich eine Vorberechnung gegenüber dem Hochlaufen lohnt.

| Symbol | Bedeutung |
|---|---|
| $n$, $\mathrm{par}(i)$ | Zahl der Knoten und Elternknoten von $i$ |
| $d(v)$, $h$ | Tiefe des Knotens $v$ (Kanten bis zur Wurzel) und größte Tiefe |
| $\mathrm{lca}(u,v)$ | tiefster gemeinsamer Vorfahr von $u$ und $v$ |
| $L$, $\mathrm{up}_k(v)$ | Zahl der Sprungstufen und Vorfahr von $v$ $2^k$ Stufen höher (höchstens die Wurzel) |
| $m$, $K$, $\sigma$ | Länge der Euler-Folge, Zahl der Tabellenstufen und Summe der Stufenlängen |
| $P_a$, $\bar c_a$ | Zugriffe der Vorberechnung und mittlere Zugriffe je Anfrage des Verfahrens $a$ |
| $Q$, $Q^*$ | Zahl der Anfragen und Schwelle, ab der sich die Vorberechnung lohnt |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/gemeinsame-vorgesetzte-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Aufgabe.** Gegeben ein Baum mit Wurzel $0$, Elternfeld $\mathrm{par}$ ($\mathrm{par}(i) < i$), Tiefe $d(v)$ (Kantenzahl bis zur Wurzel). Die LCA von $u$ und $v$ ist der tiefste Knoten, der auf beiden Wurzelwegen liegt:
        """
    )
    st.markdown(r"$$\operatorname{lca}(u,v)=\arg\max_{w \,\in\, \mathrm{Anc}(u)\cap\mathrm{Anc}(v)} d(w)$$")
    st.markdown(r"Der Abstand zweier Knoten ist")
    st.markdown(r"$$\operatorname{dist}(u,v)=d(u)+d(v)-2\,d\bigl(\operatorname{lca}(u,v)\bigr)$$")
    st.markdown(r"**Naives Hochlaufen.** Vorberechnung der Tiefen: $3(n-1)$ Zugriffe; eine Anfrage kostet")
    st.markdown(r"$$c_{\text{naiv}}(u,v)=2+\operatorname{dist}(u,v)$$")
    st.markdown(r"**Binary Lifting.** Sprungtabelle $\mathrm{up}_k(v)=\mathrm{up}_{k-1}\bigl(\mathrm{up}_{k-1}(v)\bigr)$, $\mathrm{up}_0=\mathrm{par}$ (Wurzel auf sich selbst), $L=\max\bigl(1,\lfloor\log_2 h\rfloor+1\bigr)$ Stufen für die größte Tiefe $h$. Vorberechnung")
    st.markdown(r"$$P_{\text{Lifting}}=3nL+3n-3$$")
    st.markdown(r"Eine Anfrage kostet ($\operatorname{pop}$ = Zahl der Einsen in der Binärdarstellung)")
    st.markdown(r"$$c_{\text{Lifting}}(u,v)=2+\operatorname{pop}\bigl(|d(u)-d(v)|\bigr)+\begin{cases}0 & \operatorname{lca}(u,v)\in\{u,v\}\\ 2L+1 & \text{sonst}\end{cases}$$")
    st.markdown(r"**Euler-Tour des Baums + Sparse Table.** Länge der Folge $m=2n-1$, Stufen $k=1,\dots,K$ mit $K=\lfloor\log_2 m\rfloor$, Stufe $k$ hat $m-2^k+1$ Einträge; $\sigma$ ist ihre Summe:")
    st.markdown(r"$$\sigma=\sum_{k=1}^{K}\bigl(m-2^k+1\bigr)$$")
    st.markdown(r"Vorberechnung (alle Zugriffe, gezählt im Kern und nachgerechnet gegen die Referenz) und Anfrage:")
    st.markdown(r"$$P_{\text{Euler}}=28n-16+3\sigma,\qquad c_{\text{Euler}}(u,v)=5$$")
    st.markdown(r"Die anderen beiden Zählweisen: *Faustregel* naiv $3n$, Lifting $3nL+n$, Euler $4n+2m+1+3\sigma$; *nur Schreibzugriffe* naiv $n-1$, Lifting $nL+n-1$, Euler $11n-6+\sigma$.")
    st.markdown(r"**Gesamtkosten und Schwelle.** Mit Vorberechnung $P_a$ und mittleren Kosten $\bar c_a$ je Anfrage kostet $Q$ Anfragen $P_a+Q\,\bar c_a$; gegenüber dem naiven Verfahren lohnt sich $a$ ab")
    st.markdown(r"$$Q^*=\frac{P_a-P_{\text{naiv}}}{\bar c_{\text{naiv}}-\bar c_a}\qquad(\text{nie, wenn }\bar c_a\ge\bar c_{\text{naiv}})$$")
    st.markdown(r"**Pfad, exakt.** Im Pfad mit $n$ Knoten ist $\operatorname{dist}(i,j)=|i-j|$, über alle $n^2$ geordneten Paare ($u=v$ erlaubt) gilt")
    st.markdown(r"$$\mathbb{E}\,|i-j|=\frac{n^2-1}{3n}\qquad\Rightarrow\qquad \bar c_{\text{naiv}}=2+\frac{n^2-1}{3n}$$")
    st.markdown(r"**Heavy-Light.** Ein Wurzelweg kreuzt höchstens")
    st.markdown(r"$$\lfloor\log_2 n\rfloor$$")
    st.markdown(r"leichte Kanten (an jeder leichten Kante mindestens verdoppelt sich die Teilbaumgröße).")
    st.markdown(r"**Bereichsminimum.** Für ein Feld $a$ mit verschiedenen Werten und seinen Kartesischen Baum $T(a)$ gilt für $i\le j$")
    st.markdown(r"$$\operatorname{lca}_{T(a)}(i,j)=\arg\min_{i\le t\le j}a_t$$")
    st.markdown(
        r"""
**Literatur.** M. A. Bender, M. Farach-Colton, G. Pemmasani, S. Skiena, P. Sumazin, „Lowest Common Ancestors in Trees and Directed Acyclic Graphs“
([Autorenfassung](https://www3.cs.stonybrook.edu/~bender/pub/JALG05-daglca.pdf)): Euler-Tour, Sparse Table, Blocktechnik und Kartesischer Baum (Abschnitt 2). Die dort genannten Arbeiten von Tarjan (offline),
Berkman und Vishkin sowie Cole und Hariharan (sich ändernde Bäume) sind nur nach dieser Arbeit zitiert.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
