"""AppTest: jeder Knopf, jeder Regler an den Rändern, alle Wahlen des zweiten Reiters, Permalink, PDF."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import kan_constants as C

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(params=None) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=TIMEOUT)
    for k, v in (params or {}).items():
        at.query_params[k] = v
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _metriken(at):
    return {m.label: m.value for m in at.metric}


def _texte(at):
    alle = [x.value for art in ("success", "info", "warning") for x in getattr(at, art)]
    return "\n".join(alle + [m.value for m in at.markdown] + [c.value for c in at.caption])


def test_app_loads_with_the_default_values():
    at = _fresh_app()
    m = _metriken(at)
    assert m["Ohne Ansage"] == "−3,74 Euro"
    assert m["Mit dieser Regel"] == "−3,03 Euro"
    assert m["Ein Team mehr, ohne Ansage"] == "0,00 Euro"
    assert m["Gegen den zählenden Gegner"] == "−4,25 Euro"
    assert m["Schwarzfahrt trotz Ansage"] == "90 %"
    assert "nicht mehr auf eine andere Linie wechseln" in _texte(at)


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert len(labels) >= len(C.PRESETS) + 1
    for index, label in enumerate(labels):
        at = _fresh_app()
        at.button[index].click().run()
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_pdf_button_creates_a_download():
    at = _fresh_app()
    at.button(key="pdf_knopf").click().run()
    assert not at.exception
    assert at.session_state["pdf"][0].startswith(b"%PDF")


@pytest.mark.parametrize("bluff", [C.BLUFF_MIN, 80, 100, 105, C.BLUFF_MAX])
@pytest.mark.parametrize("folge", [True, False])
def test_sidebar_controls_at_the_edges(bluff, folge):
    at = _fresh_app()
    at.sidebar.slider(key="bluff_slider").set_value(bluff)
    at.sidebar.toggle(key="folge_toggle").set_value(folge)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    assert "nan" not in " ".join(_metriken(at).values()) and "−0,00" not in _texte(at)


@pytest.mark.parametrize("tage", list(C.TAGE_WAHL))
@pytest.mark.parametrize("bluff", list(C.BLUFF_TAB_WAHL))
def test_every_choice_of_the_second_tab(tage, bluff):
    at = _fresh_app()
    at.select_slider(key="tage_wahl").set_value(tage)
    at.select_slider(key="bluff_tab").set_value(bluff)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]


def test_permalink_is_read_and_written():
    at = _fresh_app({"bluff": "110", "folge": "0", "tage": "100", "b2": "90"})
    assert at.sidebar.slider(key="bluff_slider").value == 110
    assert at.sidebar.toggle(key="folge_toggle").value is False
    assert at.select_slider(key="tage_wahl").value == 100 and at.select_slider(key="bluff_tab").value == 90
    q = at.query_params
    assert q["bluff"] in ("110", ["110"]) and q["folge"] in ("0", ["0"]) and q["tage"] in ("100", ["100"]) and q["b2"] in ("90", ["90"])


@pytest.mark.parametrize("params", [{"bluff": "99999", "tage": "-3", "b2": "1"}, {"bluff": "abc", "folge": "vielleicht", "tage": "nan"}])
def test_broken_permalink_does_not_raise(params):
    _fresh_app(params)


def test_the_zero_sum_case_says_no_gain():
    at = _fresh_app({"folge": "0"})
    assert any("Kein Gewinn möglich" in x.value for x in at.info)
    assert _metriken(at)["Ohne Ansage"] == _metriken(at)["Mit dieser Regel"]
