"""Permalink (Begrenzen, Einrasten), Presets (Schnellstart in der Seitenleiste, aktives Preset hervorgehoben)."""

import math
from dataclasses import dataclass

import streamlit as st

import kan_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    default: object
    wahl: tuple            # erlaubte Werte, aufsteigend

    @property
    def lo(self):
        return self.wahl[0]

    @property
    def hi(self):
        return self.wahl[-1]


# Regler der Seitenleiste: sie legen fest, ob ein Preset aktiv ist
SETTING_SPECS = {
    "bluff_slider": SettingSpec("bluff", C.DEFAULT_BLUFF, tuple(range(C.BLUFF_MIN, C.BLUFF_MAX + 1, C.BLUFF_STEP))),
    "folge_toggle": SettingSpec("folge", C.DEFAULT_FOLGE, (False, True)),
}
# Regler im Reiter „Der Gegner zählt nur“: stehen im Permalink, gehören aber zu keinem Preset
TAB_SPECS = {
    "tage_wahl": SettingSpec("tage", C.DEFAULT_TAGE, C.TAGE_WAHL),
    "bluff_tab": SettingSpec("b2", C.DEFAULT_BLUFF_TAB, C.BLUFF_TAB_WAHL),
}
PRESET_KEYS = {"bluff": "bluff_slider", "folge": "folge_toggle"}


def init_session_state_defaults():
    for state_key, spec in {**SETTING_SPECS, **TAB_SPECS}.items():
        if state_key not in st.session_state:
            st.session_state[state_key] = spec.default


def parse(spec, text):
    """Text aus der Adresszeile zu einem erlaubten Wert; None, wenn er nicht lesbar ist. Zahlen rasten auf den nächsten erlaubten Wert ein."""
    if isinstance(spec.default, bool):
        return {"1": True, "0": False}.get(text)
    try:
        value = float(text)
    except (ValueError, TypeError):
        return None
    if not math.isfinite(value):             # nan, inf
        return None
    return min(spec.wahl, key=lambda w: (abs(w - value), w))


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen; Unlesbares wird ignoriert."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in {**SETTING_SPECS, **TAB_SPECS}.items():
        if spec.url_param in qp:
            value = parse(spec, qp[spec.url_param])
            if value is not None:
                st.session_state[state_key] = value
    st.session_state["permalink_loaded"] = True


def sync_query_params(values):
    """`values`: {state_key: aktueller Wert}; die Adresszeile spiegelt die Konfiguration."""
    try:
        specs = {**SETTING_SPECS, **TAB_SPECS}
        for state_key, value in values.items():
            st.query_params[specs[state_key].url_param] = str(int(value))
    except Exception:
        pass


def apply_preset(name):
    """Setzt JEDEN Regler der Seitenleiste: ein Preset ohne Eintrag für einen Regler meint dessen Standardwert."""
    for key, state_key in PRESET_KEYS.items():
        st.session_state[state_key] = C.PRESETS[name].get(key, SETTING_SPECS[state_key].default)


def aktives_preset():
    """Name des Presets, dessen Werte GENAU den aktuellen Einstellungen entsprechen, sonst None."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    for name, preset in C.PRESETS.items():
        if all(st.session_state.get(state_key, spec.default) == preset.get(preset_key_of.get(state_key), spec.default) for state_key, spec in SETTING_SPECS.items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispiel laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")
