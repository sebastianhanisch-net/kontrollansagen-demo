"""Verdikte an von Hand gesetzten Werten: jede Schwelle der Art und jede Zahl im Text."""

import kan_constants as C
import kan_evaluation as ev


def test_komma_und_prozent():
    assert ev.komma(-3.0324) == "−3,03" and ev.komma(0.7066, 1) == "0,7"
    assert ev.komma(-0.0001) == "0,00" and ev.komma(-1e-15) == "0,00"
    assert ev.tausender(10000) == "10.000" and ev.tausender(10) == "10"
    assert ev.prozent(0.896) == "90 %"


def test_verdikt_besser_an_der_grenze():
    art, text = ev.verdict_regel(-3.0, -3.7, 3.7, 100, 0.5, 0.8)
    assert art == "success"
    assert "−3,00 statt −3,70" in text and "**+0,70 Euro**" in text and "+3,70 Euro" in text and "Mehr geht mit dieser Regel nicht" in text


def test_verdikt_besser_unter_der_grenze():
    art, text = ev.verdict_regel(-3.4, -3.7, 3.7, 90, 0.5, 0.8)
    assert art == "success" and "**+0,30 Euro**" in text and "An der Höchstmenge (100 %)" in text


def test_verdikt_schlechter():
    art, text = ev.verdict_regel(-4.8, -3.7, 3.7, 50, 0.5, 0.8026)
    assert art == "warning" and "**Schlechter als ohne Ansage:** −4,80 statt −3,70" in text and "etwa 80,3 %" in text


def test_verdikt_gleich():
    art, text = ev.verdict_regel(-3.7, -3.7, 3.7, 80, 0.5, 0.8)
    assert art == "info" and "Gleich wie ohne Ansage" in text


def test_verdikt_nicht_geglaubt():
    art, text = ev.verdict_regel(-3.7, -3.7, 3.7, 105, 0.5, 0.8)
    assert art == "warning" and "nicht mehr geglaubt" in text and "105 %" in text and "**−3,70 Euro**" in text
    assert "Nullsumme" not in text and "Ohne Folgeschaden" not in text
    assert "Ohne Folgeschaden" in ev.verdict_regel(-2.0, -2.0, 2.0, 110, 0.0, 1.0)[1]


def test_verdikt_ohne_folgeschaden():
    art, text = ev.verdict_regel(-2.02, -2.02, 2.02, 100, 0.0, 1.0)
    assert art == "info" and "**Kein Gewinn möglich.**" in text and "−2,02 Euro" in text
    art, text = ev.verdict_regel(-3.2, -2.02, 2.02, 50, 0.0, 1.0)
    assert art == "warning" and "−3,20 statt −2,02" in text


def test_verdikt_tage_schwellen():
    assert C.GLEICHAUF == 0.01
    art, text = ev.verdict_tage(-4.00, -4.22, 1000, 90)
    assert art == "success" and "1.000" in text and "**0,22 Euro mehr**" in text and "90 % Bluffs" in text
    assert ev.verdict_tage(-4.211, -4.22, 10, 100)[0] == "info"      # +0,009
    assert ev.verdict_tage(-4.229, -4.22, 10, 100)[0] == "info"      # -0,009
    assert ev.verdict_tage(-4.209, -4.22, 10, 100)[0] == "success"   # +0,011
    art, text = ev.verdict_tage(-4.25, -4.22, 10000, 100)
    assert art == "warning" and "**unter**" in text and "10.000" in text and "−4,22" in text


def test_satz_zuschnitt():
    assert "**0,27 Euro**" in ev.satz_zuschnitt(100, -4.2067, -3.9448)      # Differenz der angezeigten Zahlen
    text = ev.satz_zuschnitt(1000, -4.09, -3.57)
    assert "Bei 1.000 Tagen" in text and "**−4,09 Euro**" in text and "**−3,57 Euro**" in text and "**0,52 Euro**" in text


def test_verdikt_alle_anzeigen_nennt_nur_wahre_vergleiche():
    text = ev.verdict_alle(-9.12, -3.74, -6.61)
    assert "−9,12" in text and "schlechter als ohne Ansage (−3,74)" in text and "schlechter als ohne Bluffs (−6,61)" in text
    text = ev.verdict_alle(-5.0, -3.74, -4.0)
    assert "ohne Ansage" in text and "ohne Bluffs (" in text
    text = ev.verdict_alle(-4.0, -3.74, -6.61)
    assert "ohne Bluffs" not in text and "ohne Ansage" in text
    assert ev.verdict_alle(-3.0, -3.74, -6.61).endswith("je Tag.")
