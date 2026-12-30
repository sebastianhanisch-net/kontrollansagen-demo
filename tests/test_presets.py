"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen, erwartetes Verdikt je Preset."""

import pytest

import kan_constants as C
import kan_evaluation as ev
import kan_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_allowed_slider_values():
    for preset in C.PRESETS.values():
        for key, state_key in P.PRESET_KEYS.items():
            assert preset[key] in P.SETTING_SPECS[state_key].wahl


def test_first_preset_equals_the_default_settings():
    assert C.PRESETS["Bluffen bis zur Grenze"] == {"bluff": C.DEFAULT_BLUFF, "folge": C.DEFAULT_FOLGE}
    assert list(C.PRESETS)[0] == "Bluffen bis zur Grenze"


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)
    assert not set(P.TAB_SPECS) & set(P.SETTING_SPECS)


def test_tab_defaults_are_allowed_values():
    for spec in P.TAB_SPECS.values():
        assert spec.default in spec.wahl


@pytest.mark.parametrize("name,art,stichwort", [
    ("Bluffen bis zur Grenze", "success", "Besser als ohne Ansage"),
    ("Ohne Bluffs", "warning", "Schlechter als ohne Ansage"),
    ("Zu viel geblufft", "warning", "nicht mehr geglaubt"),
    ("Nullsumme", "info", "Kein Gewinn möglich"),
])
def test_each_preset_shows_the_verdict_it_promises(name, art, stichwort):
    preset = C.PRESETS[name]
    e = ev.analyse(preset["bluff"], preset["folge"])
    got_art, text = ev.verdict_regel(e.regel.wert, e.ohne, e.team_gewinn, e.bluff, e.theta, ev.schwelle_ohne(preset["folge"]))
    assert got_art == art and stichwort in text
