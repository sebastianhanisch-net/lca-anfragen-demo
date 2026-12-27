"""Layout (DEMO-PLAYBOOK §2): fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus SETTING_SPECS mit dem Preset). Der Test unten stellt
sicher, dass wirklich JEDER Regler der Seitenleiste dort steht: sonst bliebe das Preset trotz Änderung markiert."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import lca_constants as C
import lca_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")


def _app() -> AppTest:
    at = AppTest.from_file(APP, default_timeout=180)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    """Button-Typ je Preset-Name (die Preset-Buttons der Seitenleiste)."""
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    """Regler mit diesem key in der Seitenleiste oder im Hauptbereich."""
    for bereich in (at.sidebar, at.main):
        for art in REGLER_ARTEN:
            try:
                return getattr(bereich, art)(key=key)
            except KeyError:
                continue
    raise AssertionError(f"Regler {key} steht weder in der Seitenleiste noch im Hauptbereich")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)  # die ersten Buttons der Seitenleiste
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))  # das Stylesheet setzt an der Klasse des Containers an
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    typen = _typen(_app())
    assert [name for name, typ in typen.items() if typ == "primary"] == [next(iter(C.PRESETS))]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es_im_naechsten_lauf(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def test_jeder_regler_der_seitenleiste_steht_in_setting_specs():
    at = _app()
    schluessel = {w.key for art in REGLER_ARTEN for w in getattr(at.sidebar, art) if w.key}
    fehlt = schluessel - set(P.SETTING_SPECS)
    assert not fehlt, f"Regler {sorted(fehlt)} fehlen in SETTING_SPECS: ihre Änderung hebt das aktive Preset nicht auf"
    assert schluessel == set(P.SETTING_SPECS)


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app()
    spec = P.SETTING_SPECS[state_key]
    regler = _regler(at, state_key)
    if spec.options is not None:  # Auswahlregler: ein anderer erlaubter Wert, mit dem die Einstellungen zu keinem Preset passen
        aktuell = {k: _regler(at, k).value for k in P.SETTING_SPECS}

        def _passt_zu_preset(zustand):
            return any(all(zustand[sk] == p.get(pk, P.SETTING_SPECS[sk].default) for pk, sk in P.PRESET_KEYS.items()) for p in C.PRESETS.values())

        neu = next(o for o in spec.options if o != regler.value and not _passt_zu_preset({**aktuell, state_key: o}))
    else:
        neu = spec.hi if regler.value != spec.hi else spec.lo
    regler.set_value(neu).run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "primary" not in _typen(at).values()
    # erneutes Anklicken markiert wieder
    name = next(iter(C.PRESETS))
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert _typen(at)[name] == "primary"


def test_reihenfolge_der_abschnitte():
    """Kopf, Einleitung, „In einfachen Worten“, „So funktioniert“, Hauptansicht, Experimente, „Wo die Annahmen enden“, Annahmen-Expander, zuletzt „Mathematische Formulierung“."""
    at = _app()
    ueberschriften = [m.value for m in at.markdown if m.value.startswith("## ") or m.value.startswith("### ")] + [s.value for s in at.subheader]
    assert any("Wann lohnt sich das Vorrechnen" in u for u in ueberschriften)
    labels = [e.label for e in at.expander]
    assert labels[0] == "💬 In einfachen Worten" and labels[1].startswith("So funktioniert") and labels[-1] == "📐 Mathematische Formulierung"
    assert labels.count("💬 In einfachen Worten") == 1
    assert "⚠️ Annahmen, Grenzen und bekannte Probleme" in labels
    sub = [s.value for s in at.subheader]
    assert sub[-1] == "🚧 Wo die Annahmen enden" and all(s.startswith("🔬") for s in sub[:-1])
