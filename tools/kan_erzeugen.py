"""Erzeugt data/kan_tabelle.json: Werte gegen den zählenden Gegner. Braucht scipy (requirements-dev.txt), die App selbst nicht.

Aufruf (im Demo-Ordner):
  python tools/kan_erzeugen.py tabelle      Regel über N Tage (Bluffmengen BLUFF_TAB_WAHL, Tage TAGE_KURVE, je 200.000 Folgen), ein bis vier Minuten
  python tools/kan_erzeugen.py suche        bester gefundener, auf N zugeschnittener Plan ohne und mit Ansage (Zufallssuche), etwa zehn Minuten
  python tools/kan_erzeugen.py gitter       danach: mit Ansage auch nur die Bluffmenge wählen und den besseren Kandidaten behalten, etwa zwei Minuten

Die Zählergebnisse werden exakt gezogen (Kontrolltage multinomial, Blufftage je Linie unabhängig binomial), alle Zufallszahlen aus SplitMix64.
Die Suche probiert auf festen Ziehungen (bis 30 Tage tageweise, darüber Normalnäherung) und bewertet den gefundenen Plan auf neuen, exakt
gezogenen Folgen: „bester gefundener Wert“, kein Optimum."""

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
from scipy.stats import binom

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import kan_ansage as AN  # noqa: E402
import kan_beobachtung as B  # noqa: E402
import kan_constants as C  # noqa: E402
import kan_plan as P  # noqa: E402

G = np.array(C.GEWINN, dtype=float)
GI = np.array(C.GEWINN, dtype=np.int64)
S, THETA = C.STRAFE, C.THETA
LAEUFE = 200_000
SEED_TABELLE = 20261230
SEED_SUCHE = 55500000


def ziehe(seed, laeufe, N, c, q=None):
    """h[lauf, linie] = Kontrolltage (multinomial), b = Blufftage (binomial je Linie mit Anteil q/(1-c))."""
    n = len(c)
    u = B.uniforme(seed, laeufe * 2 * n).reshape(2 * n, laeufe)
    u = np.maximum(u, 2.0 ** -60)
    h = np.zeros((laeufe, n), dtype=np.int64)
    rest = np.full(laeufe, N, dtype=np.int64)
    rest_p = float(np.sum(c))
    assert abs(rest_p - 1.0) < 1e-9, "ein Team mit voller Auslastung erwartet"
    aktiv = [t for t in range(n) if c[t] > 1e-12]
    for t in aktiv[:-1]:
        p = min(1.0, c[t] / rest_p)
        h[:, t] = binom.ppf(u[t], rest, p).astype(np.int64)
        rest -= h[:, t]
        rest_p -= c[t]
    h[:, aktiv[-1]] = rest
    if q is None:
        return h, None
    b = np.zeros((laeufe, n), dtype=np.int64)
    for t in range(n):
        if q[t] > 1e-12:
            p = min(1.0, q[t] / (1.0 - c[t]))
            b[:, t] = binom.ppf(u[n + t], N - h[:, t], p).astype(np.int64)
    return h, b


def mittel(v):
    return float(v.mean()), float(v.std(ddof=1) / np.sqrt(len(v)))


def wert_mit(seed, laeufe, N, c, q):
    h, b = ziehe(seed, laeufe, N, c, q)
    v, fahrt, _ = B.antwort_mit(N, h, b, GI, S, THETA, c, q)
    w, se = mittel(v)
    return w, se, float(fahrt.mean())


def wert_ohne(seed, laeufe, N, c):
    h, _ = ziehe(seed, laeufe, N, c)
    v, _ = B.antwort_ohne(N, h, GI, S, THETA, c)
    return mittel(v)


def tabelle():
    erg = {"regel": {}, "lehrbuch": {}}
    for anteil in C.BLUFF_TAB_WAHL:
        r = AN.regel(G, S, THETA, anteil / 100.0)
        zeile = {}
        for N in C.TAGE_KURVE:
            t0 = time.time()
            w, se, fahrt = wert_mit(SEED_TABELLE + 1000 * anteil + N, LAEUFE, N, r.z, r.q)
            zeile[str(N)] = {"wert": round(w, 5), "se": round(se, 5), "fahrt": round(fahrt, 5)}
            print(f"Bluffs {anteil}, N={N}: {w:.4f} +- {se:.4f}, Fahrt trotz Ansage {fahrt:.3f} ({time.time() - t0:.1f} s)", flush=True)
        erg["regel"][str(anteil)] = zeile
    _, c, _, _ = P.lehrbuchplan(G, S, THETA)
    for N in C.TAGE_KURVE:
        w, se = wert_ohne(SEED_TABELLE + 500000 + N, LAEUFE, N, c)
        erg["lehrbuch"][str(N)] = {"wert": round(w, 5), "se": round(se, 5)}
        print(f"Lehrbuch ohne Ansage, N={N}: {w:.4f} +- {se:.4f}", flush=True)
    return erg


# --- Suche nach dem besten auf N zugeschnittenen Plan ----------------------------------------------------------------------------------

def normale(seed, form):
    anz = int(np.prod(form))
    u = B.uniforme(seed, 2 * anz)
    return (np.sqrt(-2.0 * np.log(np.maximum(u[:anz], 2.0 ** -60))) * np.cos(2.0 * np.pi * u[anz:])).reshape(form)


def feste_ziehung(N, laeufe, seed):
    if N <= 30:
        u = B.uniforme(seed, laeufe * N * 6).astype(np.float32).reshape(6, laeufe, N)
        return ("tage", u[0], [u[1 + t] for t in range(5)])
    return ("normal", normale(seed, (laeufe, 5)), normale(seed + 1, (laeufe, 5)))


def zaehlen(N, c, beta, z):
    """(h, b) aus den festen Ziehungen; beta = None: ohne Ansage."""
    art, a, b_ = z
    if art == "tage":
        linie = np.minimum(np.searchsorted(np.cumsum(c), a, side="right"), 4)
        ist = [linie == t for t in range(5)]
        h = np.stack([x.sum(axis=1) for x in ist], axis=1)
        if beta is None:
            return h, None
        return h, np.stack([((b_[t] < beta[t]) & ~ist[t]).sum(axis=1) for t in range(5)], axis=1)
    w = np.sqrt(c)
    x = w * a - c * (a @ w)[:, None]
    h = np.clip(np.rint(N * c + np.sqrt(N) * x), 0, N).astype(np.int64)
    if beta is None:
        return h, None
    frei = N - h
    b = np.clip(np.rint(beta * frei + np.sqrt(frei * beta * (1 - beta)) * b_), 0, frei).astype(np.int64)
    return h, b


def ziel_ohne(x, N, z):
    c = x[:5]
    h, _ = zaehlen(N, c, None, z)
    return float(B.antwort_ohne(N, h, GI, S, THETA, c)[0].mean())


def ziel_mit(x, N, z):
    c, beta = x[:5], x[5:]
    h, b = zaehlen(N, c, beta, z)
    return float(B.antwort_mit(N, h, b, GI, S, THETA, c, beta * (1 - c))[0].mean())


def projiziere(x):
    c = np.clip(x[:5], 0.0, 1.0)
    c = c / c.sum() if c.sum() > 0 else np.full(5, 0.2)
    i = int(np.argmax(c))
    if c[i] > 0.999:                       # keine Linie mit sicherer Kontrolle (der Bluffanteil teilt durch 1 - c)
        c[(i + 1) % 5] += c[i] - 0.999
        c[i] = 0.999
    return np.concatenate([c, np.clip(x[5:], 0.0, 1.0)])


def suche_ab(f, x0, seed, versuche, schritt):
    u = B.uniforme(seed, versuche * 8).reshape(versuche, 8)
    nv = normale(seed + 7, (versuche, len(x0)))
    x = projiziere(x0)
    best, fehl = f(x), 0
    for i in range(versuche):
        y = x.copy()
        if u[i, 0] < 0.35:                               # Kontrolle zwischen zwei Linien verschieben
            a, b = int(u[i, 1] * 5), int(u[i, 2] * 5)
            d = min(y[a], schritt * 2 * u[i, 3])
            y[a] -= d
            y[b] += d
        elif u[i, 0] < 0.75:                             # eine Größe ändern, gelegentlich auf 0 oder 1 setzen
            a = int(u[i, 1] * len(y))
            y[a] = y[a] + schritt * nv[i, a] if u[i, 4] > 0.15 else (0.0 if u[i, 5] < 0.5 else 1.0)
        else:                                            # alles ein wenig
            y += 0.5 * schritt * nv[i]
        y = projiziere(y)
        v = f(y)
        if v > best + 1e-9:
            x, best, fehl = y, v, 0
        else:
            fehl += 1
        if fehl > 50:
            schritt, fehl = max(schritt * 0.6, 0.004), 0
    return x, best


def startpunkte_ohne():
    zufall = B.uniforme(4243, 20).reshape(4, 5)
    vor = P.vorsichtiger_plan(G, S, THETA)[1]
    lehr = P.lehrbuchplan(G, S, THETA)[1]
    feste = [vor, lehr, np.array([0.45, 0.33, 0.16, 0.06, 0]), np.array([0.55, 0.45, 0, 0, 0]), np.array([0.4, 0.3, 0.3, 0, 0]), np.full(5, 0.2)]
    return [np.asarray(x, dtype=float) for x in feste + list(zufall / zufall.sum(axis=1, keepdims=True))]


def startpunkte_mit():
    out = []
    for anteil in [1.0, 0.9, 0.8]:
        r = AN.regel(G, S, THETA, anteil)
        out.append(np.concatenate([r.z, r.q / (1 - r.z)]))
    for i, c in enumerate(startpunkte_ohne()[:7]):
        beta = [np.zeros(5), np.ones(5), np.full(5, 0.5)][i % 3]
        out.append(np.concatenate([c, beta]))
    return out


def bester(f, starts, seed):
    erg = sorted((suche_ab(f, x0, seed + 100 * i, 150, 0.15) for i, x0 in enumerate(starts)), key=lambda r: -r[1])
    weiter = sorted((suche_ab(f, x, seed + 5000 + 100 * i, 500, 0.08) for i, (x, _) in enumerate(erg[:3])), key=lambda r: -r[1])
    return weiter[0][0]


def suche():
    erg = {}
    for N in C.TAGE_WAHL:
        t0 = time.time()
        z = feste_ziehung(N, 20_000 if N <= 10 or N > 30 else 8_000, SEED_SUCHE + N)
        xo = bester(lambda x: ziel_ohne(x, N, z), startpunkte_ohne(), SEED_SUCHE + 100000 + N)
        xm = bester(lambda x: ziel_mit(x, N, z), startpunkte_mit(), SEED_SUCHE + 200000 + N)
        co = xo[:5]
        cm, beta = xm[:5], xm[5:]
        wo, so = wert_ohne(SEED_SUCHE + 300000 + N, LAEUFE, N, co)
        wm, sm, _ = wert_mit(SEED_SUCHE + 400000 + N, LAEUFE, N, cm, beta * (1 - cm))
        erg[str(N)] = {"ohne": {"c": [float(v) for v in co], "wert": round(wo, 5), "se": round(so, 5)},
                       "mit": {"c": [float(v) for v in cm], "beta": [float(v) for v in beta], "wert": round(wm, 5), "se": round(sm, 5)}}
        print(f"N={N}: ohne {wo:.4f} +- {so:.4f} c={np.round(co, 3)}; mit {wm:.4f} +- {sm:.4f} c={np.round(cm, 3)} beta={np.round(beta, 3)} "
              f"({time.time() - t0:.0f} s)", flush=True)
    return erg


def gitter():
    """Zweiter Kandidat „mit Ansage“: nur die Bluffmenge wählen (60 bis 100 % in Schritten von 2, Kontrollen je Punkt neu geplant).
    Ausgewählt auf 40.000 Folgen, bewertet auf 200.000 neuen. Gespeichert wird je N der bessere der beiden Kandidaten."""
    daten = json.loads(B.TABELLE.read_text(encoding="utf-8"))
    for N in C.TAGE_WAHL:
        kandidaten = []
        for anteil in range(60, 101, 2):
            r = AN.regel(G, S, THETA, anteil / 100.0)
            kandidaten.append((wert_mit(SEED_SUCHE + 500000 + 1000 * anteil + N, 40_000, N, r.z, r.q)[0], anteil, r))
        _, anteil, r = max(kandidaten, key=lambda k: k[0])
        w, se, _ = wert_mit(SEED_SUCHE + 600000 + N, LAEUFE, N, r.z, r.q)
        alt = daten["suche"][str(N)]["mit"]
        print(f"N={N}: Bluffmenge {anteil} % gibt {w:.4f}, freie Suche {alt['wert']:.4f}", flush=True)
        if w > alt["wert"]:
            daten["suche"][str(N)]["mit"] = {"c": [float(v) for v in r.z], "beta": [float(v) for v in r.q / (1 - r.z)],
                                             "wert": round(w, 5), "se": round(se, 5), "bluffmenge": anteil}
    return daten["suche"]


def speichere(teil, werte):
    daten = json.loads(B.TABELLE.read_text(encoding="utf-8")) if B.TABELLE.exists() else {}
    daten["meta"] = {"erzeuger": "tools/kan_erzeugen.py", "laeufe": LAEUFE, "gewinn": list(C.GEWINN), "strafe": C.STRAFE, "theta": C.THETA}
    daten.update({"suche": werte} if teil in ("suche", "gitter") else werte)
    B.TABELLE.parent.mkdir(exist_ok=True)
    B.TABELLE.write_text(json.dumps(daten, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    teile = sys.argv[1:] or ["tabelle", "suche", "gitter"]
    for teil in teile:
        speichere(teil, {"tabelle": tabelle, "suche": suche, "gitter": gitter}[teil]())
    print("geschrieben:", B.TABELLE)
