"""Die ungezählten Verfahren der Wanduhr-Messung (`lca_schnell`) antworten wie die Definition."""

import pytest

import lca_baeume as B
import lca_schnell as S
from lca_rng import SplitMix64
from referenz import brute_lca

FORMEN = ["Pfad", "pfadnah", "gleichverteilt", "rekursiv", "sternnah", "Binärbaum", "8-när", "gabel", "stern"]


@pytest.mark.parametrize("form", FORMEN)
@pytest.mark.parametrize("n", [1, 2, 3, 9, 30])
def test_schnelle_verfahren_antworten_wie_die_definition(form, n):
    par = B.erzeuge(form, n, SplitMix64(n + 5))
    for name, (aufbauen, anfrage) in S.VERFAHREN.items():
        st = aufbauen(par)
        for u in range(n):
            for v in range(n):
                assert anfrage(st, u, v) == brute_lca(par, u, v), (form, n, name, u, v)
