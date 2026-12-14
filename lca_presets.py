"""Permalink (Begrenzen), Presets und Zufalls-Seed-Button (Standardmuster aus dem Demo-Portfolio).

Alle Regler der Seitenleiste stehen in SETTING_SPECS: `aktives_preset` vergleicht jeden dieser Regler mit dem Preset. Die Regler der Experimente im Hauptbereich (Beispiel, Bereichsminimum) gehören
zu keinem Preset und stehen nicht hier."""

import random
from dataclasses import dataclass

import streamlit as st

import lca_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: type
    default: object
    lo: float | None = None
    hi: float | None = None
    options: tuple | None = None  # bei Auswahlreglern die erlaubten Werte


SETTING_SPECS = {
    "form_select": SettingSpec("form", str, C.DEFAULT_FORM, options=C.FORMEN),
    "n_select": SettingSpec("n", int, C.DEFAULT_N, options=C.N_OPTIONEN),
    "q_select": SettingSpec("q", int, C.DEFAULT_Q, options=C.Q_OPTIONEN),
    "baeume_slider": SettingSpec("b", int, C.DEFAULT_BAEUME, C.BAEUME_MIN, C.BAEUME_MAX),
    "zaehl_select": SettingSpec("zw", str, C.DEFAULT_ZAEHLWEISE, options=C.ZAEHLWEISEN),
    "seed_input": SettingSpec("seed", int, C.DEFAULT_SEED, 0, C.SEED_MAX),
    "seed_anfrage_input": SettingSpec("sa", int, C.DEFAULT_SEED_ANFRAGE, 0, C.SEED_MAX),
}
PRESET_KEYS = {"form": "form_select", "n": "n_select", "q": "q_select", "baeume": "baeume_slider", "zaehlweise": "zaehl_select", "seed": "seed_input",
               "seed_anfrage": "seed_anfrage_input"}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def begrenzen(spec: SettingSpec, value):
    """Wert einer Adresszeile auf die Reglergrenzen bzw. erlaubten Auswahlwerte begrenzen; None, wenn er nicht passt."""
    if spec.options is not None:
        return value if value in spec.options else None
    if spec.lo is not None:
        value = max(spec.lo, value)
    if spec.hi is not None:
        value = min(spec.hi, value)
    return value


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = begrenzen(spec, spec.caster(qp[spec.url_param]))
            except (ValueError, TypeError):
                continue
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, value in values.items():
            st.query_params[SETTING_SPECS[state_key].url_param] = str(value)
    except Exception:
        pass


def apply_preset(name):
    """Setzt jeden Regler, auch den, zu dem das Preset nichts sagt (dann auf seinen Standardwert)."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None.

    Zustandslos: verglichen wird jeder Regler aus SETTING_SPECS (ein Preset ohne Eintrag für einen Regler meint dessen
    Standardwert) mit dem Session State. Ein später ergänzter Regler braucht nur seinen Eintrag in SETTING_SPECS,
    dann hebt auch seine Änderung die Markierung auf (tests/test_layout.py prüft das für jeden Regler)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(
            st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default)
            for state_key, spec in SETTING_SPECS.items()
        ):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    if not C.PRESETS:
        return
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(
            name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
            type="primary" if aktiv == name else "secondary",
        )


def randomize_seed():
    """Neuer Baum-Zufalls-Seed (die Anfragen behalten ihren eigenen Zufalls-Seed)."""
    st.session_state["seed_input"] = random.randint(0, C.SEED_MAX)
