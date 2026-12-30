"""Die Zahlen aus README, App-Texten, Hilfetexten und Preset-Fazits, nachgerechnet.

Geschlossene Rechnungen werden exakt (auf die angezeigte Stelle) geprüft. Die Tabellen zum zählenden Gegner sind Messungen (data/kan_tabelle.json):
Die README nennt ihre Werte, die Tests prüfen sie gegen die Datei und rechnen Stichproben mit anderem Zufall (tageweise gezogen) bzw. exakt nach."""

import json
import re
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

import kan_ansage as AN
import kan_beobachtung as B
import kan_constants as C
import kan_evaluation as ev
import kan_plan as P
import lp_referenz as L

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
APP = (ROOT / "app.py").read_text(encoding="utf-8")
DATEN = json.loads((ROOT / "data" / "kan_tabelle.json").read_text(encoding="utf-8"))
G = np.array(C.GEWINN, dtype=float)
S = C.STRAFE


def wert(anteil, theta=0.5):
    return AN.regel(G, S, theta, anteil).wert


def ohne(theta=0.5):
    return P.lehrbuchplan(G, S, theta)[0]


def zeile(readme_start):
    """Die Tabellenzeile der README, die so beginnt, als Liste der Zellen ohne die erste."""
    for z in README.splitlines():
        if z.startswith("| " + readme_start):
            return [x.strip() for x in z.strip("|").split("|")][1:]
    raise AssertionError(readme_start)


def test_beispiel_ist_das_genannte():
    assert C.GEWINN == (9, 7, 5, 4, 2) and C.TEAMS == 1 and S == 10 and C.THETA == 0.5
    assert "9, 7, 5, 4 und 2 Euro Gewinn" in README


def test_kernzahlen():
    assert ev.komma(ohne()) == "−3,74" and ev.komma(wert(1.0)) == "−3,03" and ev.komma(wert(0.0)) == "−6,61"
    assert ev.komma(wert(1.0) - ohne()) == "0,71"
    team = P.lehrbuchplan(G, S, 0.5, 2)[0]
    assert ev.komma(team) == "0,00" and ev.komma(team - ohne()) == "3,74"
    for s in ("von −3,74 auf −3,03 Euro", "fällt auf −6,61", "+3,74 statt +0,71"):
        assert s in README


def test_bluffkurve():
    erwartet = ["−6,61", "−5,64", "−4,80", "−3,93", "−3,75", "−3,39", "−3,03", "−3,74"]
    assert zeile("Betreiberwert (Euro je Tag)") == erwartet
    assert [ev.komma(wert(x)) for x in (0.0, 0.25, 0.5, 0.75, 0.8, 0.9, 1.0, 1.05)] == erwartet
    assert ev.komma(100 * ev.schwelle_ohne(True), 1) == "80,3" and "Unter rund 80,3 %" in README and "bei 80 % knapp: −3,75 statt −3,74" in README
    at_80 = ev.verdict_regel(wert(0.8), ohne(), 3.74, 80, 0.5, ev.schwelle_ohne(True))[1]
    assert "−3,75 statt −3,74" in at_80 and "etwa 80,3 %" in at_80
    assert ev.komma(wert(0.99)) == "−3,07" and "sind es −3,07" in README
    assert AN.regel(G, S, 0.5, 0.99).q[0] < AN.regel(G, S, 0.5, 1.0).q[0]
    assert wert(0.0) < ohne() < wert(1.0) and wert(1.0001) == pytest.approx(ohne())


def test_ohne_folgeschaden():
    assert ev.komma(ohne(0.0)) == ev.komma(wert(1.0, 0.0)) == "−2,02" and ev.komma(wert(0.0, 0.0)) == "−4,41"
    assert "−2,02 mit wie ohne Ansage, ohne Bluffs −4,41" in README


def test_kontrollen_und_bluffs_je_linie():
    r = AN.regel(G, S, 0.5, 1.0)
    assert zeile("Kontrolle (% der Tage)") == [ev.komma(100 * v, 1) for v in r.z]
    assert zeile("Bluff (% der Tage)") == [ev.komma(100 * v, 1) for v in r.q]
    assert zeile("Ansage (% der Tage)") == [ev.komma(100 * v, 1) for v in r.ansage]
    anteile = [f"{100 * v:.0f}" for v in r.bluff_an_ansagen[:4]]
    assert anteile == ["53", "59", "67", "71"] and zeile("Anteil der Bluffs an den Ansagen") == anteile + ["–"]
    assert r.bluff_an_ansagen[:4] == pytest.approx(S / (G[:4] + S))
    assert f"{100 * r.q.sum() / r.ansage.sum():.0f}" == "61" and "61 % Bluffs" in README


def test_alle_anzeigen_sichtbar():
    r = AN.regel(G, S, 0.5, 1.0)
    w, angesagt = AN.alle_anzeigen(G, S, 0.5, r.z, r.q)
    assert ev.komma(w) == "−9,12" and ev.prozent(angesagt) == "14 %"
    assert w < ohne() and w < wert(0.0)
    assert README.count("−9,12") == 2 and "14 % der Tage" in README


def test_100_zufallsspiele():
    o, m, n, t, gleich = [], [], [], [], 0
    for i in range(100):
        g = L.gewinne(i)
        wert_o, z, _, linie = P.lehrbuchplan(g, S, 0.5)
        r = AN.regel(g, S, 0.5, 1.0)
        o.append(wert_o)
        m.append(r.wert)
        n.append(AN.regel(g, S, 0.5, 0.0).wert)
        t.append(P.lehrbuchplan(g, S, 0.5, 2)[0])
        gleich += abs((r.wert - wert_o) - 0.5 * S * z[linie]) < 1e-9
    assert zeile("Betreiberwert |")[:4] == [ev.komma(np.mean(x)) for x in (o, m, n, t)] == ["−4,28", "−3,84", "−7,14", "−0,40"]
    assert gleich == 100 and ev.komma(np.mean(np.array(m) - o)) == "0,44"
    assert "(0,44 Euro im Mittel) ist in 100 von 100 Spielen" in README


def test_lehrbuch_spiele():
    diff = []
    for i in range(100):
        sp = L.lehrbuchspiel(i)
        diff.append(L.loese(*sp, 1, "frei") - L.loese(*sp, 1, "ohne"))
    diff = np.array(diff)
    assert (diff > -1e-7).all()                                      # Proposition 1: nie schlechter
    assert (diff > 1e-6).sum() == 11 and (diff > 0.05).sum() == 8
    assert "in nur 11 Spielen, in 8 davon mehr als 0,05 Euro" in README


def test_freiwillige_wahre_ansage():
    """Darf der Betreiber wählen, welche Kontrolle er wahr ansagt: bei θ = 0,5 nie, bei θ = 1 in 28 von 100 Spielen nützlich."""
    zaehlung = {}
    for theta in (0.5, 1.0):
        d = []
        for i in range(100):
            g = L.gewinne(i)
            d.append(L.loese(*L.fahrkarten(g, S, theta), 1, "nur_wahr") - P.lehrbuchplan(g, S, theta)[0])
        d = np.array(d)
        zaehlung[theta] = (int((d > 1e-6).sum()), float(d.max()))
    assert zaehlung[0.5][0] == 0 and zaehlung[1.0][0] == 28 and ev.komma(zaehlung[1.0][1]) == "0,35"
    assert "bei θ = 0,5 in keinem und bei θ = 1 in 28 (höchstens +0,35 Euro)" in README


def test_vorsichtiger_plan():
    v = P.vorsichtiger_plan(G, S, 0.5)[0]
    assert ev.komma(v) == "−4,22" and "(−4,22 Euro)" in README
    assert ev.komma(ohne()) == "−3,74" and "verspricht −3,74" in README


def test_tabelle_zaehlender_gegner_in_der_readme():
    assert zeile("Lehrbuch-Plan ohne Ansage") == [ev.komma(DATEN["lehrbuch"][str(n)]["wert"]) for n in C.TAGE_WAHL]
    for anteil in (100, 95, 90, 75, 50):
        assert zeile(f"Bluffs {anteil} %") == [ev.komma(DATEN["regel"][str(anteil)][str(n)]["wert"]) for n in C.TAGE_WAHL], anteil


def test_aussagen_zum_zaehlenden_gegner():
    r100 = DATEN["regel"]["100"]
    fahrt = [r100[str(n)]["fahrt"] for n in C.TAGE_WAHL]
    assert all(0.87 <= f <= 0.91 for f in fahrt) and "rund 9 von 10" in README and "rund 9 von 10" in APP
    vorsichtig = P.vorsichtiger_plan(G, S, 0.5)[0]
    assert r100["10000"]["wert"] < vorsichtig and vorsichtig - r100["10000"]["wert"] < 0.05      # knapp unter dem vorsichtigen Plan
    # bei 10 Tagen liegt die Messung im Rauschen um den vorsichtigen Plan: dort zählt die exakte Summe
    r = AN.regel(G, S, 0.5, 1.0)
    assert B.exakt_mit(10, C.GEWINN, S, 0.5, r.z, r.q)[0] < vorsichtig
    assert all(r100[str(n)]["wert"] < vorsichtig for n in C.TAGE_KURVE if n > 10) and "bei den gemessenen 10 bis 10.000 Tagen" in README
    r90 = DATEN["regel"]["90"]
    assert ev.komma(r90["100"]["wert"]) == "−4,03" and ev.komma(r90["1000"]["wert"]) == "−3,59"
    assert "nach 100 Tagen −4,03, nach 1.000 Tagen −3,59" in README


def test_fest_vorgegebene_linie_ist_etwa_die_haelfte():
    r = AN.regel(G, S, 0.5, 1.0)
    N = 2000
    for t in range(4):
        # Beobachtung einer festen Linie: h Kontrolltage, b Blufftage (Normalnäherung der Binomialzählung)
        v = B.uniforme(100 + t, 4 * 4000).reshape(4, 4000)
        z1 = np.sqrt(-2 * np.log(np.maximum(v[0], 1e-12))) * np.cos(2 * np.pi * v[1])
        z2 = np.sqrt(-2 * np.log(np.maximum(v[2], 1e-12))) * np.cos(2 * np.pi * v[3])
        h = np.rint(N * r.z[t] + np.sqrt(N * r.z[t] * (1 - r.z[t])) * z1)
        beta = r.q[t] / (1 - r.z[t])
        b = np.rint(beta * (N - h) + np.sqrt((N - h) * beta * (1 - beta)) * z2)
        assert 0.45 <= float(np.mean(G[t] * b > S * h)) <= 0.55, t


def test_exakt_bei_zehn_tagen_und_gleichstandsrichtung():
    erwartet = {1.0: ("−4,22", "−4,25"), 0.9: ("−4,16", "−4,19")}
    for anteil, (gut, schlecht) in erwartet.items():
        r = AN.regel(G, S, 0.5, anteil)
        a = B.exakt_mit(10, C.GEWINN, S, 0.5, r.z, r.q, True)[0]
        b = B.exakt_mit(10, C.GEWINN, S, 0.5, r.z, r.q, False)[0]
        assert (ev.komma(a), ev.komma(b)) == (gut, schlecht)
        zelle = DATEN["regel"][str(int(round(anteil * 100)))]["10"]
        assert zelle["wert"] == pytest.approx(a, abs=5 * zelle["se"])
        nie = B.exakt_mit(10, C.GEWINN, S, 0.5, r.z, r.q, True, False)[0]
        assert abs(nie - a) < 0.002
    assert "−4,22 (100 %) und −4,16 (90 %)" in README and "−4,25 und −4,19" in README


def test_nie_gesehene_ansage_bei_einem_tag():
    r = AN.regel(G, S, 0.5, 1.0)
    a = B.exakt_mit(1, C.GEWINN, S, 0.5, r.z, r.q)[0]
    b = B.exakt_mit(1, C.GEWINN, S, 0.5, r.z, r.q, True, False)[0]
    assert (ev.komma(a), ev.komma(b)) == ("−4,10", "−4,73") and "−4,10 statt −4,73" in README


def test_exakt_bei_einem_und_zehn_tagen_gegen_die_lehrbuch_zeile():
    c = P.lehrbuchplan(G, S, 0.5)[1]
    zelle = DATEN["lehrbuch"]["10"]
    assert zelle["wert"] == pytest.approx(B.exakt_ohne(10, C.GEWINN, S, 0.5, c), abs=5 * zelle["se"])


def tageweise(seed, laeufe, N, c, q):
    """h und b aus tageweise gezogenen Folgen (anderer Weg als die binomiale Ziehung des Erzeugers)."""
    h = np.zeros((laeufe, 5), dtype=np.int64)
    b = np.zeros((laeufe, 5), dtype=np.int64)
    beta = q / np.maximum(1.0 - c, 1e-12)
    block = 100_000 // max(N, 1) + 1
    for start in range(0, laeufe, block):
        m = min(block, laeufe - start)
        u = B.uniforme(seed + start, 6 * m * N).reshape(6, m, N)
        k = np.minimum(np.searchsorted(np.cumsum(c), u[0], side="right"), 4)
        for t in range(5):
            ist = k == t
            h[start:start + m, t] = ist.sum(axis=1)
            b[start:start + m, t] = ((u[1 + t] < beta[t]) & ~ist).sum(axis=1)
    return h, b


@pytest.mark.parametrize("anteil,N,laeufe", [(100, 100, 6000), (90, 100, 6000), (90, 1000, 1500), (95, 10000, 400)])
def test_stichproben_aus_der_tabelle_mit_anderem_zufall(anteil, N, laeufe):
    r = AN.regel(G, S, 0.5, anteil / 100)
    h, b = tageweise(987_000 + N + anteil, laeufe, N, r.z, r.q)
    v, fahrt, _ = B.antwort_mit(N, h, b, C.GEWINN, S, 0.5, r.z, r.q)
    zelle = DATEN["regel"][str(anteil)][str(N)]
    toleranz = 5 * float(v.std(ddof=1) / np.sqrt(laeufe)) + 5 * zelle["se"] + 0.002
    assert zelle["wert"] == pytest.approx(float(v.mean()), abs=toleranz)
    assert zelle["fahrt"] == pytest.approx(float(fahrt.mean()), abs=0.04)


def test_gleicher_aufwand_readme_und_datei():
    fair = DATEN["suche"]
    o = [ev.komma(fair[str(n)]["ohne"]["wert"]) for n in C.TAGE_WAHL]
    m = [ev.komma(fair[str(n)]["mit"]["wert"]) for n in C.TAGE_WAHL]
    assert zeile("ohne Ansage, auf N") == o == ["−4,20", "−4,21", "−4,09", "−3,92"]
    assert zeile("mit Ansage, auf N") == m == ["−4,04", "−3,94", "−3,57", "−3,27"]
    vorsprung = [ev.komma(round(fair[str(n)]["mit"]["wert"], 2) - round(fair[str(n)]["ohne"]["wert"], 2)) for n in C.TAGE_WAHL]
    assert zeile("Vorsprung der Ansage") == vorsprung == ["0,16", "0,27", "0,52", "0,65"]
    vorsichtig = P.vorsichtiger_plan(G, S, 0.5)[0]
    assert all(fair[str(n)]["ohne"]["wert"] > vorsichtig for n in C.TAGE_WAHL)          # „auch ohne Ansage besser“


@pytest.mark.parametrize("N,laeufe", [(10, 20000), (100, 6000), (1000, 1500)])
@pytest.mark.parametrize("art", ["ohne", "mit"])
def test_gefundene_plaene_nachgerechnet(N, laeufe, art):
    """Die gespeicherten Pläne selbst neu bewertet (tageweise gezogen)."""
    eintrag = DATEN["suche"][str(N)][art]
    c = np.array(eintrag["c"])
    assert c.sum() == pytest.approx(1.0) and (c >= 0).all()
    if art == "ohne":
        h, _ = tageweise(555_000 + N, laeufe, N, c, np.zeros(5))
        v, _ = B.antwort_ohne(N, h, C.GEWINN, S, 0.5, c)
    else:
        q = np.array(eintrag["beta"]) * (1 - c)
        h, b = tageweise(556_000 + N, laeufe, N, c, q)
        v, _, _ = B.antwort_mit(N, h, b, C.GEWINN, S, 0.5, c, q)
    toleranz = 5 * float(v.std(ddof=1) / np.sqrt(laeufe)) + 5 * eintrag["se"] + 0.002
    assert eintrag["wert"] == pytest.approx(float(v.mean()), abs=toleranz)


def test_die_suche_ohne_ansage_bei_zehn_tagen_exakt():
    c = np.array(DATEN["suche"]["10"]["ohne"]["c"])
    e = DATEN["suche"]["10"]["ohne"]
    assert e["wert"] == pytest.approx(B.exakt_ohne(10, C.GEWINN, S, 0.5, c), abs=5 * e["se"])


def test_zahlen_der_texte_in_app_und_hilfen():
    """Feste Zahlen in Anzeigetexten: Grenzen der Regler, Werte der Hilfetexte und Presets."""
    assert "100 % Bluffs, Folgeschaden 0,5" in C.PRESET_HELP["Bluffen bis zur Grenze"] and "110 %" in C.PRESET_HELP["Zu viel geblufft"]
    assert "0 % Bluffs" in C.PRESET_HELP["Ohne Bluffs"] and C.PRESETS["Ohne Bluffs"]["bluff"] == 0
    assert C.PRESETS["Zu viel geblufft"]["bluff"] == 110 and C.PRESETS["Nullsumme"] == {"bluff": 100, "folge": False}
    assert "Strafe von 10 Euro" in APP and "200.000 simulierte Beobachtungen" in APP and DATEN["meta"]["laeufe"] == 200_000
    assert DATEN["meta"]["gewinn"] == list(C.GEWINN) and DATEN["meta"]["strafe"] == S and DATEN["meta"]["theta"] == C.THETA


def test_app_zeigt_die_readme_zahlen():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=300)
    at.run()
    assert not at.exception
    text = "\n".join([m.value for m in at.markdown] + [c.value for c in at.caption])
    for s in ("−9,12", "−3,74", "−6,61", "14 %", "−3,07 statt −3,03", "2,02 Euro", "A 53 %, B 59 %, C 67 %, D 71 %", "−4,09 Euro", "−3,57 Euro"):
        assert s in text, s


def test_readme_nennt_die_testzahl():
    n = int(re.search(r"(\d+) Tests, unter anderem", README).group(1))
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", str(ROOT / "tests")],
                         capture_output=True, text=True, encoding="utf-8", stdin=subprocess.DEVNULL, cwd=ROOT).stdout
    assert n == int(re.search(r"(\d+) tests? collected", out).group(1))
