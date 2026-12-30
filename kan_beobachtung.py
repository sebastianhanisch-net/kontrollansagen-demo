"""Der zählende Gegner: sieht N Tage, schätzt je Linie, wählt einmal (nur numpy und Standardbibliothek).

Derselbe Schätzer wie in der Demo „Nur wenige Tage gesehen“: rohe Häufigkeiten aus N unabhängig gezogenen Tagen, kein Vorwissen.
  ohne Ansage: h = Tage mit Kontrolle auf der Linie, geschätzter Gegnerwert (g*N - (g+s)*h) / N.
  mit Ansage:  h = Tage mit Ansage und Kontrolle, b = Tage mit Ansage ohne Kontrolle (jede Kontrolle wird angesagt),
               geschätzter Wert der Linie ((N-h-b)*g + max(0, g*b - s*h)) / N. Nach einer Ansage fährt er schwarz, wenn g*b > s*h
               (noch nie eine Ansage gesehen: er glaubt ihr). Bei Stille fährt er schwarz.
  Er wählt die Linie mit dem größten geschätzten Wert, verzichtet, wenn keiner über 0 liegt; Gleichstand zugunsten des Betreibers: die Linie
  mit dem höchsten vollen Betreiberwert (Stille und, falls er dort trotz Ansage fährt, auch das), bei gleichem Wert die frühere Linie.
Die Vergleiche der Schätzwerte laufen bei ganzzahligen Gewinnen und Strafe in ganzen Zahlen.

Die Werte über N Tage sind vorgerechnet (data/kan_tabelle.json, Erzeuger tools/kan_erzeugen.py)."""

import json
import math
from pathlib import Path

import numpy as np

TABELLE = Path(__file__).resolve().parent / "data" / "kan_tabelle.json"
_GAMMA = np.uint64(0x9E3779B97F4A7C15)


def uniforme(seed, anzahl):
    """Die ersten `anzahl` Zahlen von kan_rng.SplitMix64(seed).random(), vektorisiert (numpy uint64 rechnet modulo 2^64)."""
    with np.errstate(over="ignore"):
        z = np.uint64(seed) + _GAMMA * np.arange(1, anzahl + 1, dtype=np.uint64)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        z = z ^ (z >> np.uint64(31))
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def linie_mit_ansage(h, b, g, s, theta, c, q, guenstig=True, glaubt_neu=True):
    """Je Lauf und Linie: (fährt er nach einer Ansage schwarz?, Betreiberwert der Linie, falls er sie wählt).

    Gleichstand nach der Ansage (g*b = s*h, mindestens eine gesehene Ansage): Er tut, was dem Betreiber lieber ist (guenstig) bzw. unlieber.
    Nie eine Ansage gesehen: Er glaubt ihr (glaubt_neu) oder nicht; das ist eine Festlegung, kein Gleichstand."""
    still = -(1.0 - c - q) * (1.0 + theta) * g          # Schwarzfahrt bei Stille
    zusatz = c * s - q * (1.0 + theta) * g              # kommt hinzu, wenn er auch nach der Ansage fährt
    z = g * b - s * h
    gleich = (z == 0) & (h + b > 0)
    lieber = (zusatz > 0) if guenstig else (zusatz < 0)
    fahrt = (z > 0) | (gleich & lieber)
    if not glaubt_neu:
        fahrt = fahrt | (h + b == 0)
    return fahrt, still + fahrt * zusatz


def antwort_mit(N, h, b, g, s, theta, c, q, guenstig=True, glaubt_neu=True):
    """Wahl des zählenden Gegners bei Ansagen; h, b: (Läufe, n) ganze Zahlen. Gibt je Lauf (Betreiberwert, Fahrt trotz Ansage, Linie; -1 = Verzicht)."""
    g = np.asarray(g, dtype=np.int64)
    h = np.asarray(h, dtype=np.int64)
    b = np.asarray(b, dtype=np.int64)
    fahrt, v = linie_mit_ansage(h, b, g, int(s), theta, np.asarray(c), np.asarray(q), guenstig, glaubt_neu)
    werte = (N - h - b) * g + np.maximum(0, g * b - int(s) * h)      # geschätzter Gegnerwert mal N, nie unter 0
    bestes = werte.max(axis=1)
    rund = np.round(v, 9)
    schluessel = np.where(werte >= bestes[:, None], rund if guenstig else -rund, -np.inf)
    wahl = schluessel.argmax(axis=1)                                # erste Linie unter den gleich guten
    zeile = np.arange(len(wahl))
    verzicht = (bestes <= 0) & (schluessel[zeile, wahl] <= 0)
    wahl = np.where(verzicht, -1, wahl)
    t = np.maximum(wahl, 0)
    return np.where(wahl < 0, 0.0, v[zeile, t]), fahrt[zeile, t] & (wahl >= 0), wahl


def antwort_ohne(N, h, g, s, theta, c, guenstig=True):
    """Wahl des zählenden Gegners ohne Ansage: je Lauf (Betreiberwert, Linie; -1 = Verzicht)."""
    g = np.asarray(g, dtype=np.int64)
    h = np.asarray(h, dtype=np.int64)
    v = np.asarray(c) * s - (1.0 - np.asarray(c)) * (1.0 + theta) * g
    werte = g * N - (g + int(s)) * h
    bestes = werte.max(axis=1)
    rund = np.round(v, 9)
    schluessel = np.where(werte >= bestes[:, None], rund if guenstig else -rund, -np.inf)
    wahl = schluessel.argmax(axis=1)
    zeile = np.arange(len(wahl))
    verzicht = (bestes <= 0) & (schluessel[zeile, wahl] <= 0)
    wahl = np.where(verzicht, -1, wahl)
    return np.where(wahl < 0, 0.0, v[np.maximum(wahl, 0)]), wahl


def aufteilungen(N, anzahl):
    """Alle Aufteilungen von N Tagen auf `anzahl` Linien."""
    if anzahl == 1:
        yield (N,)
        return
    for j in range(N + 1):
        for rest in aufteilungen(N - j, anzahl - 1):
            yield (j,) + rest


def _kontrolltage(N, c):
    """Für kleine N: (Wahrscheinlichkeit, h) je Aufteilung der Kontrolltage (ein Team, Summe c = 1)."""
    c = np.asarray(c, dtype=float)
    aktiv = [t for t in range(len(c)) if c[t] > 1e-12]
    for teil in aufteilungen(N, len(aktiv)):
        p = float(math.factorial(N))
        h = np.zeros(len(c), dtype=np.int64)
        for t, j in zip(aktiv, teil):
            h[t] = j
            p *= c[t] ** j / math.factorial(j)
        yield p, h


def exakt_ohne(N, g, s, theta, c, guenstig=True):
    """Exakter Betreiberwert ohne Ansage für kleine N (Summe über alle Aufteilungen der Kontrolltage)."""
    paare = list(_kontrolltage(N, c))
    p = np.array([x[0] for x in paare])
    h = np.array([x[1] for x in paare])
    v, _ = antwort_ohne(N, h, g, s, theta, c, guenstig)
    return float(p @ v)


def exakt_mit(N, g, s, theta, c, q, guenstig=True, glaubt_neu=True):
    """Exakt (Betreiberwert, Wahrscheinlichkeit Fahrt trotz Ansage) für kleine N.

    Gegeben die Aufteilung der Kontrolltage sind die Blufftage der Linien unabhängig binomial; summiert wird je Linie, mit welcher
    Wahrscheinlichkeit jede andere Linie in der Wahlordnung darunter liegt."""
    g = np.asarray(g, dtype=np.int64)
    c = np.asarray(c, dtype=float)
    q = np.asarray(q, dtype=float)
    n = len(g)
    beta = np.where(c < 1.0, q / np.maximum(1.0 - c, 1e-15), 0.0)
    wert, trotz, summe = 0.0, 0.0, 0.0
    for ph, h in _kontrolltage(N, c):
        schluessel, pmf, fahrten, werte_je, verzichte = [], [], [], [], []
        for t in range(n):
            frei = N - int(h[t])
            bt = np.arange(frei + 1) if beta[t] > 1e-12 else np.zeros(1, dtype=np.int64)
            if beta[t] > 1e-12:
                p = np.array([math.comb(frei, int(k)) * beta[t] ** int(k) * (1.0 - beta[t]) ** (frei - int(k)) for k in bt])
            else:
                p = np.ones(1)
            ht = np.full(len(bt), h[t])
            fahrt, v = linie_mit_ansage(ht, bt, g[t], int(s), theta, c[t], q[t], guenstig, glaubt_neu)
            werte = (N - ht - bt) * g[t] + np.maximum(0, g[t] * bt - int(s) * ht)
            rund = np.round(v, 5)
            # Wahlordnung: erst der geschätzte Wert, dann der Betreiberwert, dann die frühere Linie
            schluessel.append(werte.astype(float) * 1000.0 + (rund if guenstig else -rund) - t * 1e-6)
            pmf.append(p)
            fahrten.append(fahrt)
            werte_je.append(v)
            # wie antwort_mit: ist die beste Linie ihm 0 wert, verzichtet er, wenn das dem Betreiber lieber (bzw. unlieber) ist
            check = np.round(v, 9)
            verzichte.append((werte <= 0) & ((check if guenstig else -check) <= 0))
        for t in range(n):
            p = pmf[t].copy()
            for o in range(n):
                if o != t:
                    order = np.argsort(schluessel[o], kind="stable")
                    kum = np.concatenate([[0.0], np.cumsum(pmf[o][order])])
                    p *= kum[np.searchsorted(schluessel[o][order], schluessel[t], side="left")]
            wert += ph * float(p @ np.where(verzichte[t], 0.0, werte_je[t]))
            trotz += ph * float(p @ (fahrten[t] & ~verzichte[t]))
            summe += ph * float(p.sum())
    if abs(summe - 1.0) > 1e-6:
        raise ArithmeticError(f"Wahrscheinlichkeiten ergeben {summe}")
    return wert, trotz


def lade_tabelle(pfad=TABELLE):
    with open(pfad, encoding="utf-8") as f:
        return json.load(f)
