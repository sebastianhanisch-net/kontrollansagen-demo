"""Orakel: andere Rechenwege als die der App (LP je angegriffener Linie mit scipy, Gitter ohne Löser, Aufzählung aller Tagesfolgen).

Plattformfest: verglichen werden Werte, nie Lösungen eines Lösers."""

import itertools

import numpy as np
import pytest
from scipy.optimize import linprog

import kan_ansage as AN
import kan_beobachtung as B
import kan_constants as C
import kan_plan as P
import kan_rng
import lp_referenz as L

G = np.array(C.GEWINN, dtype=float)
S = C.STRAFE


def spiel(i, n):
    rng = kan_rng.SplitMix64(100 + i)
    return np.array([1.0 + 9.0 * rng.random() for _ in range(n)]), 4.0 + 12.0 * rng.random()


def test_lp_je_linie_bestaetigt_ohne_ansage_mit_bluff_und_nur_wahr():
    for i in range(20):
        g, s = spiel(i, 5)
        for theta in (0.0, 0.5, 1.0):
            sp = L.fahrkarten(g, s, theta)
            assert L.loese(*sp, 1, "ohne") == pytest.approx(P.lehrbuchplan(g, s, theta)[0], abs=1e-6), (i, theta)
            assert L.loese(*sp, 1, "frei") == pytest.approx(AN.regel(g, s, theta, 1.0).wert, abs=1e-6), (i, theta)
            assert L.loese(*sp, 1, "immer_wahr") == pytest.approx(AN.regel(g, s, theta, 0.0).wert, abs=1e-6), (i, theta)


def test_niveaugleichung_gegen_lp_bei_jeder_bluffmenge():
    """Kleinstes U mit g_t - (g_t + beta*s)*z_t <= U, Summe z = 1: der Plan jeder Regel bis 100 %."""
    for i in range(30):
        g, s = spiel(i, 6)
        for beta in (0.0, 0.3, 0.75, 1.0):
            n = len(g)
            A = [np.concatenate([np.eye(n)[t] * -(g[t] + beta * s), [-1.0]]) for t in range(n)]
            res = linprog(np.r_[np.zeros(n), 1.0], A_ub=np.array(A), b_ub=-g, A_eq=[np.r_[np.ones(n), 0.0]], b_eq=[1.0],
                          bounds=[(0, 1)] * n + [(0, None)], method="highs")
            assert res.status == 0
            assert AN.regel(g, s, 0.5, beta).gegnerwert == pytest.approx(res.fun, abs=1e-8), (i, beta)


def test_gitter_ohne_loeser_bei_zwei_linien():
    """Alle (z1, p, q) der angegriffenen Linie auf einem Gitter: nie besser als die App, und nah daran."""
    g, s, theta = [4.0, 2.0], 2.0, 0.5
    werte = []
    for z1 in np.linspace(0, 1, 121):
        z = [z1, 1 - z1]
        for t in (0, 1):
            o = 1 - t
            andere = max(0.0, g[o] - (g[o] + s) * z[o])
            for p in np.linspace(0, z[t], 41):
                q = np.linspace(0, 1 - z[t], 401)
                nach = -s * p + g[t] * q <= 1e-12
                still = -s * (z[t] - p) + g[t] * (1 - z[t] - q)
                wert_gegner = np.maximum(still, 0.0)
                ok = nach & (wert_gegner >= andere - 1e-12) & (still >= -1e-12)
                betreiber = (z[t] - p) * s - (1 - z[t] - q) * (1 + theta) * g[t]
                if ok.any():
                    werte.append(betreiber[ok].max())
    best = max(werte)
    app = AN.regel(g, s, theta, 1.0).wert
    assert best <= app + 1e-9 and app - best < 0.03


def _alle_folgen(N, c, q):
    """Alle Folgen von N Tagen (Kontrolllinie x Bluffmuster je Tag) mit Wahrscheinlichkeit, als (p, h, b)."""
    n = len(c)
    tag = []
    for k in range(n):
        if c[k] <= 0:
            continue
        frei = [t for t in range(n) if t != k and q[t] > 0]
        for muster in itertools.product([0, 1], repeat=len(frei)):
            p, h, b = c[k], np.zeros(n, int), np.zeros(n, int)
            h[k] = 1
            for t, m in zip(frei, muster):
                pt = q[t] / (1 - c[t])
                p *= pt if m else 1 - pt
                b[t] = m
            tag.append((p, h, b))
    idx = np.array(list(itertools.product(range(len(tag)), repeat=N)))
    P_ = np.array([x[0] for x in tag])
    return (np.prod(P_[idx], axis=1), np.array([x[1] for x in tag])[idx].sum(axis=1), np.array([x[2] for x in tag])[idx].sum(axis=1))


@pytest.mark.parametrize("N", [1, 2])
def test_exakte_summe_gegen_aufzaehlung_aller_tagesfolgen(N):
    r = AN.regel(G, S, C.THETA, 1.0)
    p, h, b = _alle_folgen(N, r.z, r.q)
    v, fahrt, _ = B.antwort_mit(N, h, b, C.GEWINN, S, C.THETA, r.z, r.q)
    wert, trotz = B.exakt_mit(N, C.GEWINN, S, C.THETA, r.z, r.q)
    assert p.sum() == pytest.approx(1.0)
    assert wert == pytest.approx(float(p @ v), abs=1e-9) and trotz == pytest.approx(float(p @ fahrt), abs=1e-9)


def test_zaehlender_gegner_gegen_eine_zweite_fassung_in_reinem_python():
    """Dieselbe Regel Zeile für Zeile neu geschrieben, mit kleinen Zufallszählungen."""
    r = AN.regel(G, S, C.THETA, 0.9)
    rng = kan_rng.SplitMix64(5)
    N = 7
    for _ in range(400):
        h = [0] * 5
        b = [0] * 5
        for _tag in range(N):
            k = rng.choice(list(r.z))
            h[k] += 1
            for t in range(5):
                if t != k and rng.random() < r.q[t] / (1 - r.z[t]):
                    b[t] += 1
        kandidaten = []
        for t, g in enumerate(C.GEWINN):
            fahrt_nach = g * b[t] > S * h[t]
            zusatz = r.z[t] * S - r.q[t] * 1.5 * g
            if g * b[t] == S * h[t] and h[t] + b[t] > 0:
                fahrt_nach = zusatz > 0
            betreiber = -(1 - r.z[t] - r.q[t]) * 1.5 * g + (zusatz if fahrt_nach else 0.0)
            geschaetzt = (N - h[t] - b[t]) * g + max(0, g * b[t] - S * h[t])
            kandidaten.append((geschaetzt, round(float(betreiber), 9), -t, fahrt_nach))
        bestes = max(kandidaten)
        v, fahrt, wahl = B.antwort_mit(N, np.array([h]), np.array([b]), C.GEWINN, S, C.THETA, r.z, r.q)
        assert wahl[0] == -bestes[2] and v[0] == pytest.approx(bestes[1], abs=1e-8) and bool(fahrt[0]) == bool(bestes[3])


def test_alle_anzeigen_gegen_tageweise_simulation():
    r = AN.regel(G, S, C.THETA, 1.0)
    wert, _ = AN.alle_anzeigen(G, S, C.THETA, r.z, r.q)
    tage = 1_000_000
    u = B.uniforme(71, 6 * tage).reshape(6, tage)
    k = np.searchsorted(np.cumsum(r.z), u[0], side="right")
    beta = r.q / (1 - r.z)
    bild = np.stack([(k == t) | (u[1 + t] < beta[t]) for t in range(5)], axis=1) @ (1 << np.arange(5))
    anz = np.zeros((32, 5))
    np.add.at(anz, (bild, k), 1.0)
    gemessen = 0.0
    for code in np.nonzero(anz.sum(axis=1))[0]:
        nach = anz[code] / anz[code].sum()
        gegner = G * (1 - nach) - S * nach
        t = int(np.argmax(gegner))
        gemessen += anz[code].sum() / tage * (S * nach[t] - 1.5 * G[t] * (1 - nach[t])) * (gegner[t] > 0)
    assert gemessen == pytest.approx(wert, abs=0.03)


def test_vorsichtiger_plan_gegen_lp():
    """max v mit: auf jeder Linie erhält der Betreiber mindestens v."""
    for i in range(30):
        g, s = spiel(i, 5)
        n = len(g)
        A = [np.concatenate([np.eye(n)[t] * -(s + 1.5 * g[t]), [1.0]]) for t in range(n)]
        res = linprog(np.r_[np.zeros(n), -1.0], A_ub=np.array(A), b_ub=-1.5 * g, A_eq=[np.r_[np.ones(n), 0.0]], b_eq=[1.0],
                      bounds=[(0, 1)] * n + [(None, None)], method="highs")
        assert res.status == 0
        assert P.vorsichtiger_plan(g, s, 0.5)[0] == pytest.approx(-res.fun, abs=1e-8), i
