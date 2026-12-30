"""Die Ansageregel (Xu, Rabinovich, Dughmi, Tambe 2015) im Fahrkartenspiel (nur numpy).

Je Linie: z = Kontrollwahrscheinlichkeit; p = Anteil der Tage „kontrolliert und Ansage“; q = Anteil „nicht kontrolliert und Ansage“ (Bluff).
Jede Kontrolle wird angesagt (p = z). Die Höchstmenge q* = z*s/g ist die Bluffmenge, bei der sich die Schwarzfahrt nach einer Ansage gerade
nicht mehr lohnt. Der Regler `anteil` gibt die Bluffs als Vielfaches von q* an (1,0 = Höchstmenge). Die Kontrollwahrscheinlichkeiten werden
für jede Regel neu geplant (Niveaugleichung)."""

import itertools
from dataclasses import dataclass

import numpy as np

import kan_plan as P


@dataclass(frozen=True)
class Regel:
    anteil: float            # Bluffs als Vielfaches der Höchstmenge
    wert: float              # Betreiberwert in Euro je Tag
    z: np.ndarray            # Kontrollwahrscheinlichkeiten
    q: np.ndarray            # Bluffs: Anteil der Tage je Linie
    gegnerwert: float        # Niveau U: so viel ist dem Gegner jede kontrollierte Linie wert
    geglaubt: bool           # lohnt die Schwarzfahrt nach einer Ansage nicht?

    @property
    def ansage(self):
        return self.z + self.q

    @property
    def bluff_an_ansagen(self):
        """Anteil der Bluffs an den Ansagen je Linie (ohne Ansage: nan)."""
        a = self.ansage
        return np.where(a > 0, self.q / np.where(a > 0, a, 1.0), np.nan)


def regel(g, s, theta, anteil, teams=1):
    """Bester Plan für die Regel „jede Kontrolle ansagen, dazu `anteil` mal die Höchstmenge Bluffs“.

    Bis 100 %: Nach der Ansage greift er nicht an (bei 100 % ist er unentschieden; gerechnet zugunsten des Betreibers). Der Linienwert für den
    Gegner ist (1-z-q)*g, der Betreiber erhält -(1+theta)*(1-z-q)*g. Über 100 %: Die Ansage wird nicht geglaubt, er greift auf der gewählten Linie
    immer an; dann ist alles wie ohne Ansage (Lehrbuch-Plan)."""
    g = np.asarray(g, dtype=float)
    if anteil <= 1.0 + 1e-12:
        u, z = P.niveau(g, g + anteil * s, teams, 0.0)
        q = anteil * z * s / g
        return Regel(float(anteil), -(1.0 + theta) * u + 0.0, z, q, u, True)
    wert, z, u, _ = P.lehrbuchplan(g, s, theta, teams)
    return Regel(float(anteil), wert, z, anteil * z * s / g, u, False)


def anzeigebilder(z, q):
    """Alle Anzeigebilder eines Tages (welche Linien sind angesagt?) mit der Wahrscheinlichkeit je kontrollierter Linie.

    Ein Team: genau eine Linie ist kontrolliert (Summe z = 1); Bluffs an den anderen Linien unabhängig mit Anteil q/(1-z)."""
    z = np.asarray(z, dtype=float)
    n = len(z)
    beta = np.where(z < 1.0, np.asarray(q) / np.maximum(1.0 - z, 1e-15), 0.0)
    bilder = {}
    for k in range(n):
        if z[k] <= 0:
            continue
        frei = [t for t in range(n) if t != k]
        for muster in itertools.product([0, 1], repeat=len(frei)):
            p = z[k]
            bild = [0] * n
            bild[k] = 1
            for t, m in zip(frei, muster):
                p *= beta[t] if m else 1.0 - beta[t]
                bild[t] = m
            if p > 0:
                bilder.setdefault(tuple(bild), np.zeros(n))[k] += p
    return bilder


def alle_anzeigen(g, s, theta, z, q):
    """Der Gegner sieht vor der Tat die Ansagen ALLER Linien (oder darf beliebig wechseln): (Betreiberwert, Anteil der Tage, an denen er eine
    angesagte Linie angreift). Er rechnet je Anzeigebild die Kontrollwahrscheinlichkeit jeder Linie neu aus; Gleichstand zugunsten des Betreibers."""
    g = np.asarray(g, dtype=float)
    n = len(g)
    wert, angesagt = 0.0, 0.0
    for bild, je_linie in anzeigebilder(z, q).items():
        p = je_linie.sum()
        nach = je_linie / p
        gegner = g * (1.0 - nach) - s * nach
        betreiber = s * nach - (1.0 + theta) * g * (1.0 - nach)
        bestes = max(float(gegner.max()), 0.0)
        kandidaten = [(round(float(betreiber[t]), 9), -t, t) for t in range(n) if gegner[t] >= bestes - P.TOL]
        if bestes <= P.TOL:
            kandidaten.append((0.0, -n, -1))
        v, _, t = max(kandidaten)
        wert += p * (0.0 if t < 0 else float(betreiber[t]))
        angesagt += p * (t >= 0 and bild[t] == 1)
    return float(wert), float(angesagt)
