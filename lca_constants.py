"""Konstanten: Regler-Grenzen, feste Annahmen, Farben und Presets.

Komplexität am Regler-Maximum (DEMO-PLAYBOOK §1c):
  n = 10.000, 30 Bäume, je 1.000 Paare: Baum erzeugen O(n), Hilfsfelder (Tiefen, Sprungtabelle) O(n log n) mit numpy, 1.000 Paare vektorisiert: etwa 0,1 s je Baum lokal;
  Experiment „Die Anfrage ist der Abstand“: höchstens 20 · 1.000 Versuche je Abstand, höchstens 8 Schritte (Pfad: 32) je Versuch;
  Experiment „Bereichsminimum“: n ≤ 30, alle Bereiche (465) mit dem Kern, unter 0,1 s;
  Beispiel „So funktioniert“: n = 11 fest, Kern mit Zählern; n = 10^5 und die Wanduhr nur eingefroren (`lca_tables.json`, Erzeuger `tools/lca_make_tables.py`)."""

# ---- Baum und Anfragen
FORMEN = ("Pfad", "pfadnah", "gleichverteilt", "rekursiv", "sternnah", "Binärbaum", "8-när")
FORM_SCHLUESSEL = {"Pfad": "pfad", "pfadnah": "pfadnah", "gleichverteilt": "gleichverteilt", "rekursiv": "rekursiv", "sternnah": "sternnah",
                   "Binärbaum": "binaer", "8-när": "breit"}
FORM_HILFE = {
    "Pfad": "Jeder Knoten hängt am vorigen (eine tiefe Genehmigungskette).",
    "pfadnah": "Mit Wahrscheinlichkeit 0,9 am vorigen Knoten, sonst an einem gleichverteilt gezogenen früheren.",
    "gleichverteilt": "Unter allen n^(n−2) beschrifteten Bäumen gleichverteilt (Prüfer-Folge), von Knoten 0 aus in Breitenordnung nummeriert.",
    "rekursiv": "Knoten i hängt an einem unter 0 … i−1 gleichverteilt gezogenen Knoten.",
    "sternnah": "Mit Wahrscheinlichkeit 0,9 an der Wurzel, sonst an einem gleichverteilt gezogenen früheren Knoten.",
    "Binärbaum": "Knoten i hängt an (i−1)//2: ein vollständiger Binärbaum (bei n = 2^h − 1).",
    "8-när": "Knoten i hängt an (i−1)//8: bis zu 8 Kinder je Knoten.",
}
FORM_ZAEHLUNG = {  # Zählweise der Bäume: in jedem Verdikt mitnennen
    "Pfad": "feste Form",
    "pfadnah": "Zufallsbaum, Knoten nacheinander angehängt, beschriftet, Wurzel 0",
    "gleichverteilt": "beschriftet, gleichverteilt unter allen n^(n−2) Bäumen, Wurzel 0 durch Umnummerieren",
    "rekursiv": "Zufallsbaum, Knoten nacheinander angehängt, beschriftet, Wurzel 0",
    "sternnah": "Zufallsbaum, Knoten nacheinander angehängt, beschriftet, Wurzel 0",
    "Binärbaum": "feste Form",
    "8-när": "feste Form",
}
DEFAULT_FORM = "gleichverteilt"
N_OPTIONEN = (100, 300, 1000, 3000, 10000)
DEFAULT_N = 10000
N_LIVE_MAX = N_OPTIONEN[-1]
Q_OPTIONEN = (1, 10, 100, 1000, 10**4, 10**5, 10**6)
DEFAULT_Q = 1000
BAEUME_MIN, BAEUME_MAX, DEFAULT_BAEUME = 1, 30, 10
SEED_MAX = 999999
DEFAULT_SEED, DEFAULT_SEED_ANFRAGE = 35, 7
PAARE = 1000                     # Anfragepaare je Baum (gleichverteilt, mit Zurücklegen, u = v erlaubt)
SEED_FAKTOR = 1000               # Baum t hat den Zufalls-Seed seed * SEED_FAKTOR + t, die Anfragen von Baum t seed_anfrage * SEED_FAKTOR + t

ZAEHLWEISEN = ("alle Zugriffe", "Faustregel", "nur Schreibzugriffe")
DEFAULT_ZAEHLWEISE = ZAEHLWEISEN[0]
ZAEHL_HILFE = {
    "alle Zugriffe": "Jedes Lesen und Schreiben eines Eintrags in einem Hilfsfeld (Tiefen, Kinderstruktur, Euler-Folge, Tabellen) zählt 1: die gezählte Vorberechnung des Kerns.",
    "Faustregel": "Grobe Zählung der Vorab-Messung: Tabelleneinträge zählen je 3 Zugriffe, die Kinderstruktur und das Lesen der Tiefen in der Euler-Tour fehlen (Formeln in der README).",
    "nur Schreibzugriffe": "Nur das Schreiben von Einträgen zählt (ein Maß für den Platz); Anfragen lesen nur.",
}

# ---- Experiment „Die Anfrage ist der Abstand“
ABSTAND_MAX_ZUFALLSBAUM = 8      # längere Wege enden in Zufallsbäumen fast immer in einem Blatt
ABSTAND_MAX_PFAD = 32
ABSTAND_VERSUCHE = 20            # höchstens PAARE * ABSTAND_VERSUCHE Startknoten je Abstand
ABSTAND_MIN_WEGE = 30            # darunter gilt der Abstand als nicht erzeugbar (nicht gemessen)

# ---- Experiment „Bereichsminimum“
FELD_MAX = 30
FELD_MIN = 2
DEFAULT_FELD_N = 12

# ---- Beispiel „So funktioniert“ (festes Organigramm mit 11 Stellen, erfunden)
BEISPIEL_PAR = (-1, 0, 0, 0, 1, 1, 3, 4, 6, 6, 8)
BEISPIEL_NAMEN = ("Leitung", "Vertrieb", "Technik", "Einkauf", "Vertrieb Nord", "Vertrieb Süd", "Einkauf Mitte", "Nord 1", "Einkauf West", "Einkauf Ost", "West 1")

# ---- Farben (Seite, hell und dunkel lesbar)
COLOR_NAIV = "#4c78a8"
COLOR_LIFTING = "#d9a441"
COLOR_EULER = "#2F6B65"
COLOR_ANDERE = "rgba(150,150,150,0.55)"
COLOR_ROT = "#c0504d"
COLOR_GRAU = "rgba(130,130,130,0.7)"
VERFAHREN = ("naiv", "lifting", "euler")
VERFAHREN_NAME = {"naiv": "naives Hochlaufen", "lifting": "Binary Lifting", "euler": "Euler-Tour des Baums + Sparse Table"}
VERFAHREN_KURZ = {"naiv": "naiv", "lifting": "Lifting", "euler": "Euler + Sparse"}
VERFAHREN_FARBE = {"naiv": COLOR_NAIV, "lifting": COLOR_LIFTING, "euler": COLOR_EULER}

PRESETS = {
    "Standardfall: gleichverteilt, n = 10.000": {"form": "gleichverteilt", "n": 10000, "q": 1000, "seed": DEFAULT_SEED, "seed_anfrage": DEFAULT_SEED_ANFRAGE, "baeume": DEFAULT_BAEUME,
                                                   "zaehlweise": DEFAULT_ZAEHLWEISE},
    "Pfad: Vorrechnen lohnt früh": {"form": "Pfad", "n": 10000, "q": 1000, "seed": DEFAULT_SEED, "seed_anfrage": DEFAULT_SEED_ANFRAGE, "baeume": DEFAULT_BAEUME,
                                    "zaehlweise": DEFAULT_ZAEHLWEISE},
    "Rekursiv bei Q = 10^5: Zugriffe gegen Zeit": {"form": "rekursiv", "n": 10000, "q": 10**5, "seed": DEFAULT_SEED, "seed_anfrage": DEFAULT_SEED_ANFRAGE, "baeume": DEFAULT_BAEUME,
                                                    "zaehlweise": DEFAULT_ZAEHLWEISE},
    "8-när bei Q = 10^6: Euler lohnt erst spät": {"form": "8-när", "n": 10000, "q": 10**6, "seed": DEFAULT_SEED, "seed_anfrage": DEFAULT_SEED_ANFRAGE, "baeume": DEFAULT_BAEUME,
                                                   "zaehlweise": DEFAULT_ZAEHLWEISE},
    "Sternnah: ohne Effekt": {"form": "sternnah", "n": 10000, "q": 10**6, "seed": DEFAULT_SEED, "seed_anfrage": DEFAULT_SEED_ANFRAGE, "baeume": DEFAULT_BAEUME,
                              "zaehlweise": DEFAULT_ZAEHLWEISE},
    "Faustregel statt Zählung: Q* verschiebt sich": {"form": "gleichverteilt", "n": 10000, "q": 10**4, "seed": DEFAULT_SEED, "seed_anfrage": DEFAULT_SEED_ANFRAGE, "baeume": DEFAULT_BAEUME,
                                                       "zaehlweise": "Faustregel"},
}
PRESET_HELP = {
    "Standardfall: gleichverteilt, n = 10.000": "Gleichverteilter Baum mit 10.000 Knoten, 1.000 Anfragen, Band über 10 Bäume: bei dieser Anfragezahl ist das naive Hochlaufen am billigsten; Euler gegen naiv hat die Schwelle Q* bei rund 8.200 Anfragen (alle Zugriffe gezählt).",
    "Pfad: Vorrechnen lohnt früh": "Pfad mit 10.000 Knoten: die naive Anfrage kostet im Mittel über 3.000 Zugriffe; Q* gegen naiv liegt bei rund 125 Anfragen (Lifting) und rund 300 (Euler). Das Experiment zum Abstand zeigt den Pfad bis Abstand 32.",
    "Rekursiv bei Q = 10^5: Zugriffe gegen Zeit": "Rekursiver Baum mit 10.000 Knoten und 100.000 Anfragen: nach Zugriffen ist Euler am billigsten (Q* rund 80.000), nach der Wanduhr (eingefroren) noch nicht (Q* rund 130.000). Siehe das Experiment „Zugriffe sind keine Zeit“.",
    "8-när bei Q = 10^6: Euler lohnt erst spät": "8-närer Baum mit 10.000 Knoten und einer Million Anfragen: Euler gegen naiv hat Q* bei rund 187.000. Bei Q = 10^5 ist naiv noch am billigsten, bei Q = 10^6 Euler. Q der Seitenleiste ändern zeigt den Umschlag.",
    "Sternnah: ohne Effekt": "Fast alle Knoten hängen an der Wurzel: das naive Hochlaufen kostet im Mittel 4,2 Zugriffe (Euler 5, Lifting 9,2); in allen 10 Bäumen und unter allen drei Zählweisen hat die Vorberechnung keine Schwelle.",
    "Faustregel statt Zählung: Q* verschiebt sich": "Wie der Standardfall mit Q = 10.000, aber mit der groben Faustregel für die Vorberechnung: Q* von Euler gegen naiv sinkt um etwa ein Fünftel (von rund 8.200 auf rund 6.600). Experiment „Falle: O(1) heißt nicht: immer am besten“.",
}
PRESET_ZIEL = {
    "Standardfall: gleichverteilt, n = 10.000": "Hauptansicht (Gesamtkosten und Schwelle Q*).",
    "Pfad: Vorrechnen lohnt früh": "Hauptansicht und Experiment „Die Anfrage ist der Abstand“ (Abstand bis 32).",
    "Rekursiv bei Q = 10^5: Zugriffe gegen Zeit": "Hauptansicht und Experiment „Zugriffe sind keine Zeit“.",
    "8-när bei Q = 10^6: Euler lohnt erst spät": "Hauptansicht (die Schwelle liegt zwischen Q = 10^5 und Q = 10^6).",
    "Sternnah: ohne Effekt": "Hauptansicht (Fall ohne Effekt: naiv bleibt am billigsten).",
    "Faustregel statt Zählung: Q* verschiebt sich": "Experiment „Falle: O(1) heißt nicht: immer am besten“.",
}
