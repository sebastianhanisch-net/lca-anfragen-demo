"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, Begrenzung der Adresszeile; Preset ohne Effekt."""

import lca_constants as C
import lca_evaluation as ev
import lca_presets as P


def test_every_preset_has_help_target_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP) == set(C.PRESET_ZIEL)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name] and C.PRESET_ZIEL[name]


def test_preset_values_are_inside_the_regler_bounds():
    for name, p in C.PRESETS.items():
        assert p["form"] in C.FORMEN and p["n"] in C.N_OPTIONEN and p["q"] in C.Q_OPTIONEN and p["zaehlweise"] in C.ZAEHLWEISEN, name
        assert C.BAEUME_MIN <= p["baeume"] <= C.BAEUME_MAX and 0 <= p["seed"] <= C.SEED_MAX and 0 <= p["seed_anfrage"] <= C.SEED_MAX, name


def test_default_preset_equals_the_default_settings():
    erstes = next(iter(C.PRESETS))
    assert ev.Settings(**C.PRESETS[erstes]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_jedes_preset_unterscheidet_sich_von_jedem_anderen():
    werte = [tuple(sorted(p.items())) for p in C.PRESETS.values()]
    assert len(set(werte)) == len(werte)


def test_begrenzen_auswahl_und_zahl():
    form = P.SETTING_SPECS["form_select"]
    assert P.begrenzen(form, "Pfad") == "Pfad" and P.begrenzen(form, "Stern") is None
    n = P.SETTING_SPECS["n_select"]
    assert P.begrenzen(n, 1000) == 1000 and P.begrenzen(n, 999) is None
    b = P.SETTING_SPECS["baeume_slider"]
    assert P.begrenzen(b, 0) == C.BAEUME_MIN and P.begrenzen(b, 999) == C.BAEUME_MAX
    s = P.SETTING_SPECS["seed_input"]
    assert P.begrenzen(s, -4) == 0 and P.begrenzen(s, 10**9) == C.SEED_MAX


def test_preset_ohne_effekt_sternnah_hat_ueberall_keine_schwelle():
    """Das Preset „Sternnah: ohne Effekt“ stimmt: in allen Bäumen und unter allen Zählweisen hat die Vorberechnung keine Schwelle."""
    p = C.PRESETS["Sternnah: ohne Effekt"]
    a = ev.analyse(ev.Settings(**p))
    for zw in C.ZAEHLWEISEN:
        for v in ("lifting", "euler"):
            sw = ev.schwelle(a, v, zw)
            assert sw["nie"] == sw["von"] == p["baeume"], (zw, v)
    assert ev.gewinner(ev.median_gesamt(a, p["q"])) == "naiv"
