"""Prüfer-Dekodierer und Zufallsgenerator (Kopien der Vorlage) und Baumerzeuger, Zufallswege."""

import hashlib
import itertools
from pathlib import Path

import pytest

import lca_baeume as B
import lca_constants as C
import lca_pruefer as P
from lca_rng import SplitMix64
from referenz import adjacency, bfs_distance

ROOT = Path(__file__).resolve().parent.parent


def kodiere(n, kanten):
    """Prüfer-Folge aus einem Baum (naive Umkehrung: n - 2 mal das kleinste Blatt entfernen und seinen Nachbarn notieren)."""
    adj = {v: set() for v in range(n)}
    for u, v in kanten:
        adj[u].add(v)
        adj[v].add(u)
    folge = []
    for _ in range(n - 2):
        blatt = min(v for v in adj if len(adj[v]) == 1)
        nachbar = next(iter(adj[blatt]))
        folge.append(nachbar)
        adj[nachbar].discard(blatt)
        del adj[blatt]
    return folge


def test_handwert_prueferfolge():
    # Folge (2, 2, 3, 3), n = 6: von Hand: kleinstes Blatt 0 an 2, Blatt 1 an 2, Blatt 2 an 3, Blatt 4 an 3, Rest 3-5
    assert sorted(tuple(sorted(e)) for e in P.decode((2, 2, 3, 3), 6)) == [(0, 2), (1, 2), (2, 3), (3, 4), (3, 5)]


def test_zwei_knoten_und_drei_knoten():
    assert P.decode((), 2) == [(0, 1)]
    assert sorted(tuple(sorted(e)) for e in P.decode((1,), 3)) == [(0, 1), (1, 2)]


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_alle_folgen_geben_verschiedene_baeume_und_die_umkehrung_stimmt(n):
    gesehen = set()
    for folge in itertools.product(range(n), repeat=n - 2):
        kanten = P.decode(folge, n)
        assert len(kanten) == n - 1
        assert kodiere(n, kanten) == list(folge)
        gesehen.add(frozenset(frozenset(e) for e in kanten))
    assert len(gesehen) == n ** (n - 2)  # 1296 für n = 6


def test_ungueltige_eingaben():
    with pytest.raises(ValueError):
        P.decode((0, 0), 3)
    with pytest.raises(ValueError):
        P.decode((), 1)
    with pytest.raises(ValueError):
        B.erzeuge("Pfad", 0, SplitMix64(1))
    with pytest.raises(ValueError):
        B.breiten_eltern(3, [(0, 1)])


def test_splitmix64_ankerwerte():
    # Referenzfolge des Verfahrens (Vigna) für den Startwert 0
    rng = SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_kopie_gleich_der_vorlage_im_website_repo_vom_stand_der_demo():
    """Die Quelle der Kopie ist `tools/templates/rng_splitmix64_exact.py` des Website-Repos; hier steht ihr Hash (Zeilenenden auf LF vereinheitlicht)."""
    quelle = (ROOT / "lca_rng.py").read_bytes().replace(b"\r\n", b"\n")
    assert hashlib.sha256(quelle).hexdigest() == "d69b2b2fd67c1234cc0d79249676a662a2189d02803eea7d2edfb04b7a505a3f"


@pytest.mark.parametrize("form", list(B.ERZEUGER))
@pytest.mark.parametrize("n", [1, 2, 3, 10, 57])
def test_erzeuger_geben_gueltige_breitenordnung(form, n):
    par = B.erzeuge(form, n, SplitMix64(n))
    assert len(par) == n and par[0] == -1
    assert all(0 <= par[i] < i for i in range(1, n))  # Eltern stehen vor ihren Kindern: ein Baum mit Wurzel 0


def test_anzeigenamen_und_schluessel_fuehren_zum_selben_baum():
    for name, schluessel in C.FORM_SCHLUESSEL.items():
        assert B.erzeuge(name, 40, SplitMix64(9)) == B.erzeuge(schluessel, 40, SplitMix64(9))
    assert set(C.FORMEN) == set(C.FORM_SCHLUESSEL) == set(C.FORM_HILFE) == set(C.FORM_ZAEHLUNG)


def test_feste_formen():
    assert B.pfad(5) == [-1, 0, 1, 2, 3]
    assert B.stern(5) == [-1, 0, 0, 0, 0]
    assert B.binaer(7) == [-1, 0, 0, 1, 1, 2, 2]
    assert B.breit(12) == [-1, 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1]  # 8-när: Knoten 1..8 an 0, 9..16 an 1
    assert B.gabel(7) == [-1, 0, 0, 1, 2, 3, 4]


def test_sternnah_pfadnah_und_rekursiv_haben_die_beschriebene_form():
    n = 4000
    par = B.sternnah(n, SplitMix64(5))
    assert 0.89 < sum(1 for i in range(1, n) if par[i] == 0) / (n - 1) < 0.93  # 0,9 plus 0,1 · Anteil am Knoten 0 aus der Gleichverteilung
    par = B.pfadnah(n, SplitMix64(5))
    assert 0.89 < sum(1 for i in range(1, n) if par[i] == i - 1) / (n - 1) < 0.93
    par2 = B.rekursiv(n, SplitMix64(5))
    assert sum(1 for i in range(1, n) if par2[i] == 0) / (n - 1) < 0.05  # rekursiv: Knoten 0 hat nur etwa ln n Kinder


def test_gleichverteilt_trifft_alle_beschrifteten_baeume_n4_im_richtigen_verhaeltnis():
    """n = 4 hat 16 beschriftete Bäume: 4 Sterne und 12 Pfade; nach der Breitenumnummerierung bleibt ein Stern 4/16 = 1/4 der Bäume."""
    rng = SplitMix64(11)
    sterne = 0
    for _ in range(4000):
        adj = B.adjazenz(B.gleichverteilt(4, rng))
        sterne += sorted(len(a) for a in adj) == [1, 1, 1, 3]
    assert 0.22 < sterne / 4000 < 0.28  # Erwartung 4/16 = 0,25 bei 4000 Ziehungen (Standardfehler 0,007)


def test_hilfen():
    assert B.kinder([-1, 0, 0, 1]) == [[1, 2], [3], [], []]
    assert B.kanten([-1, 0, 0, 1]) == [(0, 1), (0, 2), (1, 3)]
    assert B.tiefen([-1, 0, 0, 1]) == [0, 1, 1, 2]
    assert B.adjazenz([-1, 0, 0, 1]) == adjacency([-1, 0, 0, 1])


@pytest.mark.parametrize("form", ["Pfad", "gleichverteilt", "rekursiv", "8-när"])
def test_wegpaare_haben_genau_den_gewuenschten_abstand(form):
    par = B.erzeuge(form, 300, SplitMix64(4))
    for d in (1, 2, 5):
        paare, versuche = B.wegpaare(par, d, 60, 1200, SplitMix64(d))
        assert versuche <= 1200 and len(paare) <= 60
        for u, v in paare:
            assert bfs_distance(par, u, v) == d      # Abstand durch Breitensuche, nicht durch das Elternfeld


def test_wegpaare_im_stern_gibt_es_nur_bis_abstand_zwei():
    paare, _ = B.wegpaare(B.stern(30), 3, 50, 500, SplitMix64(1))
    assert paare == []          # Weg ohne Umkehr der Länge 3 gibt es im Stern nicht: jeder Weg endet nach 2 Kanten in einem Blatt
