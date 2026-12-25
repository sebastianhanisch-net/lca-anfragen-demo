# Gemeinsame Vorgesetzte finden: LCA-Anfragen mit und ohne Vorberechnung – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-lca-anfragen-demo.streamlit.app/)**

Stück der Baum-Linie „Struktur“ (`baeume-struktur`) in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Im Stück zur Mitte eines Baumnetzes (`baum-zentrum-demo`)
kommt die Heavy-Light-Zerlegung vor; hier ist sie nur ein Absatz mit Zahlen, kein viertes Verfahren (die Kante dorthin ist ein Verweis, kein Aufbau). Vehikel ist ein erfundenes **Organigramm**:
**Wer ist die erste gemeinsame Vorgesetzte zweier Stellen?** (**LCA**, lowest common ancestor). Alle Daten sind erfunden; Anwendungsbeispiel ist das Organigramm, die Demo gibt keine Beratung.

## Warum dieses Problem

Eine einzelne LCA-Anfrage lässt sich ohne jede Vorbereitung beantworten (zwei Elternzeigerketten hochlaufen). Wer viele Anfragen an denselben Baum stellt, kann **vorrechnen**: eine Sprungtabelle (Binary Lifting) oder
eine Euler-Tour des Baums mit Sparse Table, die jede Anfrage mit 5 Zugriffen beantwortet. Die Kernfrage der Demo: **Ab wie vielen Anfragen Q zahlt sich das Vorrechnen aus (Schwelle Q\*), und
sagt die Zahl der Zugriffe voraus, was die Uhr misst?** „O(1) je Anfrage“ ist keine Antwort darauf: die Vorberechnung kostet mit.

**Kernbotschaft (gemessen, siehe Befunde):** Für gleichverteilte Bäume mit 10.000 Knoten liegt die Schwelle der Euler-Tour gegen das naive Hochlaufen (Zählweise alle Zugriffe, gleichverteilte Anfragepaare, fester Baum) im Median bei rund 8.500 Anfragen (Band über 30 Bäume
5.984 bis 11.416), für rekursive Bäume bei rund 79.000, für den 8-nären Baum bei rund 187.000, im Pfad bei rund 300, und für „sternnahe“ Bäume gibt es sie nie. Je nach Zählweise der Vorberechnung verschiebt sich Q\* im Standardfall um den Faktor 2,86.
Nach der Uhr (reines Python, ein Rechner, eingefroren; eine Wiederholung unter anderer Rechnerlast fiel anders aus, siehe Ehrliche Grenzen) liegt Q\* in 10 von 14 Zellen im Band 0,5 bis 2 um Q\* nach Zugriffen oder ist wie dort „nie“ (2 Zellen, sternnah); in 4 Zellen gibt es nach der Uhr keine Schwelle.

## Modell

Baum mit n Knoten, **beschriftet**, Wurzel 0, Elternfeld par(i) < i, par(0) = −1; Tiefe d(v) = Kanten bis zur Wurzel. **Zähleinheit: Feldzugriff** = Lesen oder Schreiben eines Eintrags in einem Hilfsfeld; lokale Variablen,
der Stapel der Tiefensuche und das Verzeichnis der Tabellenstufen zählen nicht; das Elternfeld ist Eingabe (sein Lesen zählt, sein Anlegen nicht). Die Vorberechnung wird mitgezählt.

| Verfahren | Vorberechnung (alle Zugriffe) | eine Anfrage |
|---|---|---|
| naives Hochlaufen | 3(n − 1) (Tiefen) | 2 + Abstand(u, v) |
| Binary Lifting | 3nL + 3n − 3, L = max(1, ⌊log₂ h⌋ + 1) für die größte Tiefe h | 2 + (Einsen im Tiefenunterschied) + [kein Vorfahr] · (2L + 1) |
| Euler-Tour des Baums + Sparse Table | 28n − 16 + 3σ, σ = Σₖ (m − 2ᵏ + 1), m = 2n − 1, k = 1 … ⌊log₂ m⌋ | immer 5 (durch den Bau festgelegt, nicht gemessen) |

* **Zählweisen der Vorberechnung** (Seitenleiste): *alle Zugriffe* (wie oben), *Faustregel* (Tabelleneinträge je 3 Zugriffe, ohne Kinderstruktur und ohne das Lesen der Tiefen in der Euler-Tour: naiv 3n, Lifting 3nL + n,
  Euler 4n + 2m + 1 + 3σ), *nur Schreibzugriffe* (naiv n − 1, Lifting nL + n − 1, Euler 11n − 6 + σ). Die Anfrage zählt immer alle Zugriffe.
* **Gesamtkosten und Schwelle:** Kosten(Q) = Vorberechnung + Q · Mittel je Anfrage; Q\* = (P_a − P_naiv) ÷ (Mittel_naiv − Mittel_a), „nie“, wenn das Mittel des Verfahrens a nicht unter dem naiven liegt.
* **Anfragepaare:** je Baum 1.000 gleichverteilte Paare (u, v), mit Zurücklegen, u = v erlaubt. Baum t hat den Zufalls-Seed `Seed · 1000 + t`, die Anfragen von Baum t `Seed der Anfragen · 1000 + t`.
* **Baumformen** (immer mit Zählweise genannt, „Zufallsbaum“ gibt es nur mit Formangabe): **Pfad**; **pfadnah** (Vater i − 1 mit Wahrscheinlichkeit 0,9, sonst gleichverteilt unter den früheren); **gleichverteilt**
  (beschriftet, jeder der n^(n−2) Bäume gleich wahrscheinlich, Prüfer-Folge, von 0 aus in Breitenordnung umnummeriert); **rekursiv** (Knoten i hängt an einem gleichverteilt gezogenen früheren); **sternnah** (Wurzel mit
  Wahrscheinlichkeit 0,9, sonst gleichverteilt); **Binärbaum** (Vater (i − 1)//2); **8-när** (Vater (i − 1)//8). Nur in den Tests: Gabel (zwei lange Pfade) und Stern.
* Formeln und Lesehilfe: Expander „📐 Mathematische Formulierung“ der App.

## Methodik

Die App zeigt oben ein festes Organigramm mit 11 Stellen (Antworten und Zugriffe der drei Verfahren für zwei wählbare Stellen), dann die Hauptansicht (Gesamtkosten gegen Q, Schwelle Q\*, Band über die Bäume der Seitenleiste),
dann Experimente mit Verdikt. Das Verdikt ist eine reine Funktion gerechneter Zahlen. Die große Auswertung läuft über ein schnelles Kostenmodell (`lca_kosten.py`: Formeln und eine vektorisierte LCA); der zählende Kern
(`lca_verfahren.py`) und eine unabhängige Referenz mit zählender Listenklasse (`tests/referenz.py`) prüfen es in den Tests auf allen Paaren kleiner Bäume.

1. **Die Anfrage kostet den Abstand:** je Abstand d bis zu 1.000 Paare (Wege ohne Umkehr), Zufallsbäume bis d = 8, Pfad bis d = 32.
2. **Falle „O(1) heißt nicht: immer am besten“:** Q\* unter den drei Zählweisen; Pfad exakt aus den Formeln, Euler-Vorberechnung je Knoten für n = 1.000 bis 1.000.000.
3. **Zugriffe sind keine Zeit:** dieselben Verfahren in reinem Python, eingefroren (`lca_tables.json`, erzeugt von `tools/lca_make_tables.py`, `--check` rechnet die deterministischen Teile neu); Wanduhr und Zugriffe stehen getrennt.
4. **Brücke Bereichsminimum:** ein Feld mit n ≤ 30 verschiedenen Werten wird zum Kartesischen Baum; die LCA ist die Position des Minimums, für alle Bereiche mit dem Kern geprüft.

Heavy-Light-Zerlegung, Offline-Verfahren und die Blockvariante mit linearer Vorberechnung kommen nur als Absatz vor. Gelesen dazu: M. A. Bender, M. Farach-Colton, G. Pemmasani, S. Skiena, P. Sumazin,
„Lowest Common Ancestors in Trees and Directed Acyclic Graphs“ ([Autorenfassung](https://www3.cs.stonybrook.edu/~bender/pub/JALG05-daglca.pdf), Abschnitte 1, 2 und Anhang A.1): Euler-Tour, Sparse Table mit O(n log n)
Vorberechnung, Blocktechnik mit linearer Vorberechnung (als sequentielle Fassung des Verfahrens von Berkman und Vishkin), Kartesischer Baum. Den Offline-Fall (Tarjan) und sich ändernde Bäume (Cole und Hariharan) nennt
diese Demo nur nach dieser Arbeit.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stehen in `tests/test_claims.py`; die der eingefrorenen Tabelle werden dort aus `lca_tables.json` gelesen, die deterministischen Teile zusätzlich neu gerechnet. Zeiten sind Wanduhrzeiten des Rechners
der Messung (Windows, Python 3.14, ein Prozess unter paralleler Last anderer Prozesse) und werden im Test nie als feste Zahl, nur als Ordnung geprüft. „Bäume“ sind beschriftete Bäume der genannten Form.

| Frage | Befund |
|---|---|
| Handbeispiel (11 Stellen) | Vorberechnung 30 (naiv), 129 (Lifting), 466 (Euler; Faustregel 261); die sechs Handanfragen kosten zusammen 31, 46 und 30 Zugriffe. Heavy-Light (Test-Referenz): 164 und 40. |
| Standardfall (gleichverteilt, n = 10.000, 10 Bäume, Zufalls-Seeds 35 und 7) | Zugriffe je Anfrage im Median 126,1 (naiv), 21,8 (Lifting), 5 (Euler). Q\* gegen naiv: Euler 8.213 (Band 6.775 bis 10.224), Lifting 2.419 (Band 2.029 bis 2.986). Bei Q = 1.000 ist naiv am billigsten, bei 10.000 Lifting, ab 100.000 Euler. |
| Zählweise (derselbe Fall) | Q\* Euler gegen naiv: 8.213 (alle Zugriffe), 6.557 (Faustregel), 2.876 (nur Schreibzugriffe), Faktor 2,86 zwischen größtem und kleinstem Wert; die Faustregel liegt um rund ein Fünftel unter der Zählung. |
| Streuung über Bäume (n = 10.000, 30 Bäume, je Form) | Q\* Euler gegen naiv, Median (Minimum bis Maximum): siehe Tabelle unten. Eine Einzelzahl ohne Band wird nicht berichtet. |
| Pfad exakt (Mittel über alle n² Paare) | Q\* Euler gegen naiv bei n = 10.000: 297,8 (alle Zugriffe), 237,7 (Faustregel), 104,3 (nur Schreibzugriffe). Euler-Vorberechnung je Knoten (alle Zugriffe): 81,8 (n = 1.000), 102,2 (10.000), 122,1 (100.000), 141,7 (1.000.000). |
| Abstand (n = 10.000, Zufalls-Seeds 35 und 7) | Naiv kostet an allen gefundenen Wegen genau 2 + d, Euler 5 (naiv ist bei d = 1 und 2 billiger, bei d = 3 gleich, ab d = 4 teurer). Im Pfad kostet das Lifting 2 + (Einsen in d): zwischen 3 und 7 für d bis 32, bei d = 31 sind es 7. In gleichverteilten, rekursiven, sternnahen und 8-nären Bäumen ist der Mittelwert des Liftings für kein gemessenes d (bis 8, soweit genug Wege gefunden wurden) kleiner als der des naiven Hochlaufens; einzelne senkrechte Wege sind billiger (Abstand 2 zu einer Vorgesetzten der Vorgesetzten: Lifting 3 gegen naiv 4). |
| Sternnah | Naiv kostet im Mittel 4,2 Zugriffe je Anfrage (Euler 5, Lifting 9,2); in allen 30 Bäumen und unter allen drei Zählweisen gibt es für Euler und Lifting keine Schwelle. |
| Heavy-Light (nur Absatz, Test-Referenz) | Pfad: jede Anfrage genau 4 Zugriffe. Vollständiger Binärbaum mit 511 Knoten, alle 261.121 Paare: 28,188 Zugriffe, naiv 14,094 (genau die Hälfte), Euler 5; höchstens 8 = ⌊log₂ 511⌋ leichte Kanten je Wurzelweg. |
| Wanduhr (eingefroren, reines Python) | Q\* nach der Uhr liegt in 10 von 14 Zellen (7 Formen, n = 10.000 und 100.000) im Band 0,5 bis 2 um Q\* nach Zugriffen oder beide sind „nie“; in 4 Zellen (8-när bei n = 10.000, rekursiv, Binärbaum und 8-när bei n = 100.000) hat Euler nach der Uhr keine Schwelle. Rekursiv, n = 100.000: Euler 0,67 gegen naiv 0,53 Mikrosekunden je Anfrage (Median), in dieser Messung nicht besser; die Mikrosekunden hängen an der Rechnerlast (eine Wiederholung: etwa 1,11 gegen 0,94, gleiche Reihenfolge). |
| Bereichsminimum | Für alle Permutationen von 1 bis 6 und alle Bereiche ist die LCA im Kartesischen Baum die Position des Minimums. |

**Streuung der Schwelle Q\* (Euler gegen naiv, alle Zugriffe), Median (Minimum bis Maximum) über 30 Bäume:**

| Form | n | Q\* Euler: Median (Minimum bis Maximum) | 5 % bis 95 % | Q\* Lifting: Median (Minimum bis Maximum) |
|---|---|---|---|---|
| Pfad | 10.000 | 296 (285 bis 312) | 288 bis 310 | 126 (121 bis 132) |
| pfadnah | 10.000 | 10.216 (8.499 bis 12.675) | 9.003 bis 11.575 | 2.986 (2.408 bis 3.885) |
| gleichverteilt | 10.000 | 8.524 (5.984 bis 11.416) | 6.883 bis 10.053 | 2.488 (1.839 bis 3.415) |
| rekursiv | 10.000 | 79.376 (70.946 bis 84.091) | 73.141 bis 83.299 | 47.416 (32.355 bis 59.359) |
| sternnah | 10.000 | nie (in 30 von 30 Bäumen) | – | nie (in 30 von 30 Bäumen) |
| Binärbaum | 10.000 | 56.394 (55.754 bis 57.095) | 55.816 bis 56.934 | 11.192 (10.978 bis 11.457) |
| 8-när | 10.000 | 187.235 (184.603 bis 190.563) | 186.051 bis 189.510 | 120.968 (111.801 bis 135.542) |
| Pfad | 100.000 | 359 (346 bis 372) | 348 bis 366 | 154 (148 bis 159) |
| pfadnah | 100.000 | 84.767 (72.949 bis 96.932) | 74.768 bis 93.339 | 20.079 (17.807 bis 23.658) |
| gleichverteilt | 100.000 | 31.180 (22.653 bis 41.136) | 23.376 bis 39.942 | 8.371 (6.147 bis 11.190) |
| rekursiv | 100.000 | 696.054 (633.094 bis 726.570) | 659.410 bis 721.463 | 194.643 (160.256 bis 213.706) |
| sternnah | 100.000 | nie (in 30 von 30 Bäumen) | – | nie (in 30 von 30 Bäumen) |
| Binärbaum | 100.000 | 492.520 (488.501 bis 497.331) | 489.091 bis 495.326 | 98.020 (96.637 bis 99.555) |
| 8-när | 100.000 | 1.583.618 (1.567.986 bis 1.595.495) | 1.569.796 bis 1.593.447 | 298.310 (288.832 bis 304.672) |

Die Bäume jeder Zelle haben die Zufalls-Seeds 35 · 1.000 + t (t = 0 bis 29), die Anfragen 7 · 1.000 + t, je 1.000 Paare; „5 % bis 95 %“ sind Quantile (lineare Interpolation) über die 30 Bäume.

## Befunde und Korrekturen gegenüber der Planung

* Der Plan nannte für gleichverteilte Bäume mit n = 10.000 ein Mittel von 141,3 naiven Zugriffen je Anfrage und Q\* = 7.279 aus einem einzigen Baum. Die Messung über 30 Bäume zeigt Median 8.524 und Band 5.984 bis 11.416 (Mittel je Anfrage im Baum: 91,9 bis 170,7); die
  Zahl eines einzelnen Baums hängt vom Zufalls-Seed ab und wird nicht berichtet.
* Der Plan nannte für das Lifting im Pfad „3 bis 4 für jedes d bis 32“. Das ist falsch: das Lifting kostet 2 + (Einsen in d), bei d = 31 sind es 7.
* „Sternnah: ohne Effekt“ ist der einzige Fall ohne Schwelle. Der 8-näre Baum zeigt dagegen einen Umschlag zwischen Q = 100.000 (naiv am billigsten) und Q = 1.000.000 (Euler am billigsten); das Preset sagt es so.

## Ehrliche Grenzen

* Feste Bäume: ändert sich der Baum, sind alle Tabellen neu zu bauen; Verfahren für wechselnde Bäume gibt es (Cole und Hariharan, zitiert nach Bender u. a.), sie sind nicht gebaut.
* Q\* gilt für gleichverteilte Anfragepaare; liegen die Anfragen nahe beieinander (Abstand 1 und 2), ist das naive Hochlaufen je Anfrage billiger als die Euler-Tour. Gegen das Lifting gilt das nicht durchweg (im Pfad bei Abstand 2: 3 gegen 4 Zugriffe).
* Die 5 Zugriffe der Euler-Tour folgen aus dem Bau der Anfrage, sie sind nicht gemessen; die Vorberechnung wächst mit n log n (mit der Blocktechnik wird sie linear, Bender u. a., Abschnitt 2.4; nicht gebaut).
* Zugriffe sind keine Sekunden: die Zeiten stammen von einem Rechner, wenigen Bäumen je Zelle (5 bei n = 10.000, 3 bei n = 100.000) und mehreren Wiederholungen; sie sind eine Beobachtung, keine Konstante. Eine Wiederholung der Wanduhr mit denselben Zufalls-Seeds unter anderer Rechnerlast ergab nach derselben Zählung 8 statt 10 von 14 Zellen; für rekursive Bäume mit n = 10.000 stieg das Verhältnis von Q\* nach der Uhr zu Q\* nach Zugriffen von 1,62 auf 5,26, für den Binärbaum von 1,99 auf 4,11. Die 4 Zellen ohne Schwelle nach der Uhr blieben dieselben.
* Nur erfundene Bäume (sieben Formen), live bis n = 10.000 (je Baum 1.000 Paare), n = 100.000 nur eingefroren.
* Die Bäume des Abstandsexperiments entstehen durch Wege ohne Umkehr von gleichverteilten Startknoten; Startknoten mit langen möglichen Wegen werden häufiger gezogen (benannte Verzerrung).

## Verifikation

- **Kern gegen Handrechnung:** der 11-Knoten-Baum (`tests/conftest.py`, Tiefen, Euler-Tour, Sprungtabelle, Stufenlängen, Vorberechnung und sechs Anfragen von Hand; `tests/test_verfahren.py`).
- **Kern gegen unabhängige Referenz:** zählende Listenklasse in `tests/referenz.py` (Lesen und Schreiben einzeln), alle Paare in neun Baumformen (n = 1 bis 40), dazu die Antworten gegen die Vorfahrenmengen der Definition.
- **Orakel:** `networkx.lowest_common_ancestor` (nur Dev-Abhängigkeit) und die Definition über die Wurzelwege, Abstand durch Breitensuche, Pfadmittel in Brüchen (`tests/test_oracle_lca_anfragen.py`).
- **Fehlerfinder:** Lifting mit einer Stufe zu wenig, Euler ohne Tausch von u und v, naiv ohne Tiefenausgleich, Heavy-Light mit der Tiefe des Knotens statt des Kopfes: die Orakel erkennen jede.
- **Kostenmodell:** Vorberechnungsformeln (alle Zugriffe, nur Schreibzugriffe) und Anfragekosten gegen Kern und Referenz auf allen Paaren (`tests/test_kosten.py`).
- **Verdikte** an von Hand gesetzten Werten (`tests/test_verdicts.py`), **Zahlen** der README, der Presets und der App (`tests/test_claims.py`), **eingefrorene Tabelle** (`tests/test_tables.py`).
- **Zufall:** SplitMix64-Kopie mit Hash-Test, Prüfer-Dekodierer mit Handwert und Umkehrung für alle Folgen bis n = 6 (`tests/test_baeume.py`).
- **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Regler am Minimum und Maximum), Layout (Schnellstart oben, fester Kopf, jede Regleränderung hebt die Markierung auf), Footer, Laufzeit-Importe, Hilfsmodul-Aktualisierung (`modul_frisch`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App (Gerüst nach DEMO-PLAYBOOK §2) |
| `lca_baeume.py` | Baumerzeuger (sieben Formen, dazu Gabel und Stern für Tests), Zufallswege für das Abstandsexperiment |
| `lca_bereich.py` | Brücke Bereichsminimum: Kartesischer Baum, alle Bereiche gegen die Aufzählung |
| `lca_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Presets |
| `lca_evaluation.py` | Gesamtkosten, Schwellen, Verdikte, Tabellen der Experimente |
| `lca_kosten.py` | Formeln der Vorberechnung und Anfragekosten, vektorisierte LCA (numpy) für die große Auswertung |
| `lca_layout.py` | Fester Kopf (Stylesheet) |
| `lca_presets.py` | Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben), Zufalls-Seed-Button |
| `lca_pruefer.py` | Prüfer-Dekodierer (Kopie, mit Handwert-Test) |
| `lca_rng.py` | SplitMix64 (Kopie der Vorlage, Hash-Test) |
| `lca_schnell.py` | die drei Verfahren in reinem Python ohne Zähler (für die Wanduhr-Messung) |
| `lca_tables.json` | eingefrorene Tabellen: Band über 30 Bäume, Wanduhr |
| `lca_verfahren.py` | zählender Kern: die drei Verfahren mit Zugriffszähler |
| `lca_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `modul_frisch.py` | lädt nach einem Update geänderte Hilfsmodule neu (Kopie aus dem Portfolio, mit Test) |
| `requirements-dev.txt` | Laufzeit plus pytest und networkx (nur Tests) |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Referenz mit zählender Liste, Handwerte, Orakel, Formeltests, Verdikte, Zahlen der README, Tabellen, Presets, Layout, AppTest-Smoke-Test, Footer, Laufzeit-Importe |
| `tools/lca_make_tables.py` | erzeugt und prüft `lca_tables.json` (`--only band` oder `--only zeit`, `--check`) |

## Bewusst nicht umgesetzt

* Heavy-Light-Zerlegung als viertes Verfahren (nur Absatz mit gemessenen Zahlen), Tarjans Offline-Verfahren, die Blockvariante mit linearer Vorberechnung, dynamische Bäume.
* Größere Bäume live: n = 100.000 nur eingefroren.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly und NumPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
