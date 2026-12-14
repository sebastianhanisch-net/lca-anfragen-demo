"""Brücke Bereichsminimum: Kartesischer Baum und LCA gegen das aufgezählte Minimum."""

import itertools

import pytest

import lca_bereich as BE
from referenz import brute_lca


def test_kartesischer_baum_von_hand():
    # a = [3, 1, 2]: Minimum 1 an Position 1 ist die Wurzel, links Position 0 (Wert 3), rechts Position 2 (Wert 2)
    assert BE.kartesischer_baum([3, 1, 2]) == [1, -1, 1]
    # a = [1, 2, 3]: eine Kette nach rechts
    assert BE.kartesischer_baum([1, 2, 3]) == [-1, 0, 1]
    assert BE.kartesischer_baum([3, 2, 1]) == [1, 2, -1]


@pytest.mark.parametrize("n", [1, 2, 3, 4, 5, 6])
def test_alle_permutationen_lca_gleich_minimum(n):
    for a in itertools.permutations(range(1, n + 1)):
        pr = BE.bereichs_pruefung(list(a))
        assert pr["stimmt"] == pr["gesamt"] == n * (n + 1) // 2


def test_kartesischer_baum_nach_definition_per_vorfahren():
    """Zweiter Weg: LCA im Elternfeld des Kartesischen Baums über die Wurzelwege (Definition), gegen das Minimum."""
    for a in itertools.permutations(range(1, 6)):
        par = BE.kartesischer_baum(list(a))
        for i in range(5):
            for j in range(i, 5):
                assert brute_lca(par, i, j) == min(range(i, j + 1), key=lambda t: a[t])      # brute_lca arbeitet auch auf einem Elternfeld ohne par[i] < i


def test_feld_wuerfeln_ist_permutation_und_reproduzierbar():
    f = BE.feld_wuerfeln(12, 3)
    assert sorted(f) == list(range(1, 13)) and f == BE.feld_wuerfeln(12, 3) and f != BE.feld_wuerfeln(12, 4)


def test_breitenordnung_und_lca_im_baum():
    a = BE.feld_wuerfeln(15, 9)
    par_pos = BE.kartesischer_baum(a)
    par, nummer = BE.in_breitenordnung(par_pos)
    assert par[0] == -1 and all(0 <= par[i] < i for i in range(1, 15))
    assert sorted(nummer) == list(range(15))
    lca, mn = BE.lca_im_baum(a, 2, 9)
    assert lca == mn == min(range(2, 10), key=lambda t: a[t])
