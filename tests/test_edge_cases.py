"""Randfälle: Reglerränder, Nullsumme, Gleichstände, Linien ohne Kontrolle, genug Teams, ein einziger Tag."""

import numpy as np
import pytest

import kan_ansage as AN
import kan_beobachtung as B
import kan_constants as C
import kan_evaluation as ev
import kan_plan as P
import kan_presets as KP

G = np.array(C.GEWINN, dtype=float)


@pytest.mark.parametrize("bluff", [0, 5, 75, 80, 85, 100, 105, 125])
@pytest.mark.parametrize("folge", [True, False])
def test_alle_reglerraender_liefern_zulaessige_plaene(bluff, folge):
    e = ev.analyse(bluff, folge)
    r = e.regel
    assert r.z.sum() == pytest.approx(1.0) and (r.z >= 0).all() and (r.z <= 1).all()
    assert (r.q >= 0).all() and (r.z + r.q <= 1 + 1e-12).all()
    assert np.isfinite(r.wert) and r.geglaubt == (bluff <= 100)


def test_linie_ohne_kontrolle_wird_nie_angesagt():
    r = AN.regel(G, C.STRAFE, C.THETA, 1.0)
    assert r.z[4] == 0 and r.q[4] == 0 and np.isnan(r.bluff_an_ansagen[4])


def test_zwei_gleiche_linien():
    r = AN.regel([3.0, 3.0], 2.0, 0.5, 1.0)
    assert r.z == pytest.approx([0.5, 0.5])
    assert P.lehrbuchplan([3.0, 3.0], 2.0, 0.5)[3] == 0                    # gleich gut für den Betreiber: die frühere Linie


def test_genug_teams_schrecken_alle_ab():
    wert, z, u, linie = P.lehrbuchplan(G, C.STRAFE, C.THETA, teams=2)
    assert u == 0.0 and wert == pytest.approx(0.0) and z.sum() <= 2 + 1e-9
    assert (G - (G + C.STRAFE) * z <= 1e-12).all()


def test_antwort_verzichtet_wenn_nichts_lohnt():
    wert, linie = P.antwort([1.0, 1.0], 10.0, 0.5, np.array([0.5, 0.5]))
    assert wert == 0.0 and linie == -1


def test_exakte_rechnung_kennt_den_verzicht():
    """Zwei gleiche Linien, zwei Tage: Je eine Kontrolle und ein Bluff je Linie lassen alle Schätzwerte 0, dann verzichtet er (Wert 0).

    Der Sollwert 45/32 stammt aus der Aufzählung aller Tagesfolgen."""
    wert, trotz = B.exakt_mit(2, [1, 1], 10, 0.5, [0.5, 0.5], [0.25, 0.25])
    assert wert == pytest.approx(1.40625) and trotz == pytest.approx(0.375)


def test_ein_tag_und_ungueltige_gleichstandsrichtung():
    r = AN.regel(G, C.STRAFE, C.THETA, 1.0)
    gut = B.exakt_mit(1, C.GEWINN, C.STRAFE, C.THETA, r.z, r.q, True)[0]
    schlecht = B.exakt_mit(1, C.GEWINN, C.STRAFE, C.THETA, r.z, r.q, False)[0]
    nie = B.exakt_mit(1, C.GEWINN, C.STRAFE, C.THETA, r.z, r.q, True, False)[0]
    assert schlecht == pytest.approx(gut)                                   # bei einem Tag ändert die Richtung nichts
    assert nie < gut                                                        # die Festlegung „er glaubt ihr“ zählt


def test_gleichstand_nach_der_ansage_entscheidet_zugunsten_des_betreibers():
    """g*b = s*h: Fahrt nur, wenn das dem Betreiber lieber ist; ungünstig gerade umgekehrt."""
    g, s = np.array([5]), 10
    h, b = np.array([1]), np.array([2])                                      # 5*2 = 10*1
    for c, q, lieber in [(0.5, 0.05, True), (0.1, 0.3, False)]:
        zusatz = c * s - q * 1.5 * 5
        assert (zusatz > 0) == lieber
        assert bool(B.linie_mit_ansage(h, b, g, s, 0.5, c, q, True)[0][0]) == lieber
        assert bool(B.linie_mit_ansage(h, b, g, s, 0.5, c, q, False)[0][0]) == (not lieber)


def test_nie_gesehene_ansage_wird_geglaubt():
    z = np.zeros(1, dtype=int)
    assert not B.linie_mit_ansage(z, z, np.array([5]), 10, 0.5, 0.2, 0.1)[0][0]
    assert B.linie_mit_ansage(z, z, np.array([5]), 10, 0.5, 0.2, 0.1, glaubt_neu=False)[0][0]


@pytest.mark.parametrize("text,erwartet", [("100", 100), ("101", 100), ("103", 105), ("-40", 0), ("9999", 125), ("inf", None), ("nan", None), ("abc", None), ("", None)])
def test_permalink_rastet_ein_oder_ignoriert(text, erwartet):
    spec = KP.SETTING_SPECS["bluff_slider"]
    assert KP.parse(spec, text) == erwartet


def test_permalink_schalter_und_tage():
    assert KP.parse(KP.SETTING_SPECS["folge_toggle"], "0") is False and KP.parse(KP.SETTING_SPECS["folge_toggle"], "1") is True
    assert KP.parse(KP.SETTING_SPECS["folge_toggle"], "ja") is None
    assert KP.parse(KP.TAB_SPECS["tage_wahl"], "500") == 100 and KP.parse(KP.TAB_SPECS["tage_wahl"], "1000000") == 10000
