"""Kern gegen die Handrechnung auf der Mini-Instanz (zwei Linien, Gewinne 4 und 2, Strafe 2, Folgeschaden 0,5) und Eigenschaften.

Handrechnung: 4 - 6*z1 = 2 - 4*z2 mit z1 + z2 = 1 ergibt z = (3/5, 2/5) und Gegnerwert 2/5. Betreiber ohne Ansage: Linie 1 -6/5, Linie 2 -1.
Mit Ansage q = z*s/g = (3/10, 2/5), Betreiber -(1/10)*1,5*4 = -3/5."""

from fractions import Fraction as Fr

import numpy as np
import pytest

import kan_ansage as AN
import kan_beobachtung as B
import kan_constants as C
import kan_plan as P
import kan_rng

G = np.array(C.GEWINN, dtype=float)


def test_hand_ohne_ansage(mini):
    g, s, theta = mini
    wert, z, u, linie = P.lehrbuchplan(g, s, theta)
    assert z == pytest.approx([3 / 5, 2 / 5]) and u == pytest.approx(2 / 5)
    assert wert == pytest.approx(-1.0) and linie == 1
    assert P.betreiber_je_linie(g, s, theta, z) == pytest.approx([-6 / 5, -1.0])


def test_hand_mit_ansage_bis_zur_grenze(mini):
    g, s, theta = mini
    r = AN.regel(g, s, theta, 1.0)
    assert r.z == pytest.approx([3 / 5, 2 / 5]) and r.q == pytest.approx([3 / 10, 2 / 5])
    assert r.wert == pytest.approx(-3 / 5) and r.gegnerwert == pytest.approx(2 / 5) and r.geglaubt
    assert r.bluff_an_ansagen == pytest.approx([1 / 3, 1 / 2])                        # s / (g + s)
    assert r.wert - P.lehrbuchplan(g, s, theta)[0] == pytest.approx(theta * s * 2 / 5)   # Gewinn theta*s*z


def test_hand_jede_kontrolle_wahr_nie_bluff(mini):
    g, s, theta = mini
    r = AN.regel(g, s, theta, 0.0)
    assert r.z == pytest.approx([2 / 3, 1 / 3]) and r.gegnerwert == pytest.approx(4 / 3) and r.wert == pytest.approx(-2.0)
    z_alt = AN.regel(g, s, theta, 1.0).z                                              # dieselben Kontrollen, nur wahr angesagt
    assert -(1 + theta) * max((1 - z_alt) * np.array(g)) == pytest.approx(-12 / 5)


def test_hand_90_und_50_prozent_bluffs(mini):
    g, s, theta = mini
    for anteil, z1, u, wert in [(0.9, Fr(29, 48), Fr(119, 240), Fr(-119, 160)), (0.5, Fr(5, 8), Fr(7, 8), Fr(-21, 16))]:
        r = AN.regel(g, s, theta, anteil)
        assert r.z[0] == pytest.approx(float(z1)) and r.gegnerwert == pytest.approx(float(u)) and r.wert == pytest.approx(float(wert))


def test_hand_ein_beobachteter_tag(mini):
    """N = 1, 100 % Bluffs: -47/50, Schwarzfahrt trotz Ansage in 7 von 10 Fällen."""
    g, s, theta = mini
    r = AN.regel(g, s, theta, 1.0)
    wert, trotz = B.exakt_mit(1, g, s, theta, r.z, r.q)
    assert wert == pytest.approx(-47 / 50) and trotz == pytest.approx(7 / 10)


def test_ueber_der_hoechstmenge_wird_nicht_geglaubt():
    ohne = P.lehrbuchplan(G, C.STRAFE, C.THETA)[0]
    for anteil in (1.0001, 1.05, 1.25):
        r = AN.regel(G, C.STRAFE, C.THETA, anteil)
        assert not r.geglaubt and r.wert == pytest.approx(ohne)
    r = AN.regel(G, C.STRAFE, C.THETA, 1.25)
    kontrolliert = r.z > 0
    assert (-C.STRAFE * r.z + G * r.q)[kontrolliert].min() > 0                        # nach der Ansage lohnt die Schwarzfahrt
    assert (r.z + r.q <= 1.0).all()


def test_nach_der_ansage_ist_er_bei_100_prozent_unentschieden_und_darunter_abgeschreckt():
    r = AN.regel(G, C.STRAFE, C.THETA, 1.0)
    assert -C.STRAFE * r.z + G * r.q == pytest.approx(np.zeros(5), abs=1e-12)
    r = AN.regel(G, C.STRAFE, C.THETA, 0.99)
    assert (-C.STRAFE * r.z + G * r.q)[r.z > 0].max() < 0


def test_bei_100_prozent_bleiben_kontrollen_und_gegnerwert_wie_ohne_ansage():
    for theta in (0.0, 0.5):
        _, z, u, _ = P.lehrbuchplan(G, C.STRAFE, theta)
        r = AN.regel(G, C.STRAFE, theta, 1.0)
        assert r.z == pytest.approx(z) and r.gegnerwert == pytest.approx(u)


def test_wert_waechst_mit_der_bluffmenge_bis_zur_grenze():
    werte = [AN.regel(G, C.STRAFE, C.THETA, a / 100).wert for a in range(0, 101, 1)]
    assert all(b > a for a, b in zip(werte, werte[1:]))


def test_gewinn_ist_theta_mal_strafe_mal_kontrolle_in_zufallsspielen():
    from lp_referenz import gewinne
    for i in range(100):
        g = gewinne(i)
        for theta in (0.0, 0.25, 0.5, 1.0):
            ohne, z, _, linie = P.lehrbuchplan(g, C.STRAFE, theta)
            assert AN.regel(g, C.STRAFE, theta, 1.0).wert - ohne == pytest.approx(theta * C.STRAFE * z[linie], abs=1e-9), (i, theta)


def test_umbenennen_der_linien_aendert_nichts():
    perm = [3, 0, 4, 2, 1]
    for anteil in (0.0, 0.5, 1.0, 1.1):
        a = AN.regel(G, C.STRAFE, C.THETA, anteil)
        b = AN.regel(G[perm], C.STRAFE, C.THETA, anteil)
        assert b.wert == pytest.approx(a.wert) and b.z == pytest.approx(a.z[perm]) and b.q == pytest.approx(a.q[perm])


def test_vorsichtiger_plan_sichert_auf_jeder_linie_denselben_wert():
    v, c = P.vorsichtiger_plan(G, C.STRAFE, C.THETA)
    je = P.betreiber_je_linie(G, C.STRAFE, C.THETA, c)
    assert c.sum() == pytest.approx(1.0) and je.min() == pytest.approx(v)


def test_schneller_zufall_ist_der_aus_kan_rng():
    for seed in (0, 1, 20261230, 2**40 + 7):
        rng = kan_rng.SplitMix64(seed)
        assert B.uniforme(seed, 200).tolist() == [rng.random() for _ in range(200)]
