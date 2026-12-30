"""Unabhängiger Rechenweg für die Tests: je angegriffener Linie ein lineares Programm (scipy) über Kontrollwahrscheinlichkeiten und Ansageregel.

Er setzt weder die Niveaugleichung noch eine Monotonie in z voraus und gilt für beliebige Auszahlungen.
  bk, bu: Betreiber, wenn die angegriffene Linie kontrolliert / nicht kontrolliert ist; gk, gu: dasselbe für den Gegner.
  p = P(kontrolliert und Ansage), q = P(nicht kontrolliert und Ansage) der angegriffenen Linie.
  art: 'frei' (p, q beliebig), 'ohne' (p = q = 0), 'nur_wahr' (q = 0, p frei: jede Ansage stimmt), 'immer_wahr' (q = 0, p = z, auf allen Linien).
Nach der Ansage lohnt der Angriff nicht (p*gk + q*gu <= 0). Die anderen Linien brauchen keine Ansage: ihr Wert für den Gegner ist
max(0, z*gk + (1-z)*gu), bei 'immer_wahr' max(0, (1-z)*gu). Verzicht des Gegners ist möglich und gibt 0 für beide."""

import numpy as np
from scipy.optimize import linprog

import kan_rng


def fahrkarten(g, s, theta):
    g = np.asarray(g, dtype=float)
    n = len(g)
    return np.full(n, float(s)), -(1.0 + theta) * g, np.full(n, -float(s)), g.copy()


def loese(bk, bu, gk, gu, teams, art):
    n = len(bk)
    bestes = -np.inf
    for t in range(n):
        N, P, Q = n + 2, n, n + 1
        A, b, Aeq, beq = [], [], [], []

        def zeile():
            return np.zeros(N)

        r = zeile(); r[P] = 1; r[t] = -1; A.append(r); b.append(0.0)                          # p <= z
        r = zeile(); r[Q] = 1; r[t] = 1; A.append(r); b.append(1.0)                           # q <= 1 - z
        r = zeile(); r[P] = gk[t]; r[Q] = gu[t]; A.append(r); b.append(0.0)                   # nach Ansage kein Angriff
        W = zeile(); W[t] = gk[t] - gu[t]; W[P] = -gk[t]; W[Q] = -gu[t]                       # Gegnerwert der Linie = W.x + gu[t]
        A.append(-W); b.append(gu[t])                                                         # >= 0
        for o in range(n):
            if o == t:
                continue
            r = -W.copy()
            r[o] += -gu[o] if art == "immer_wahr" else gk[o] - gu[o]
            A.append(r); b.append(gu[t] - gu[o])                                              # keine andere Linie ist ihm mehr wert
        r = zeile(); r[:n] = 1; A.append(r); b.append(teams)
        if art in ("nur_wahr", "immer_wahr", "ohne"):
            r = zeile(); r[Q] = 1; Aeq.append(r); beq.append(0.0)
        if art == "immer_wahr":
            r = zeile(); r[P] = 1; r[t] = -1; Aeq.append(r); beq.append(0.0)
        if art == "ohne":
            r = zeile(); r[P] = 1; Aeq.append(r); beq.append(0.0)
        ziel = zeile(); ziel[t] = -(bk[t] - bu[t]); ziel[P] = bk[t]; ziel[Q] = bu[t]
        res = linprog(ziel, A_ub=np.array(A), b_ub=np.array(b), A_eq=np.array(Aeq) if Aeq else None, b_eq=beq or None,
                      bounds=[(0, 1)] * N, method="highs")
        if res.status == 0:
            bestes = max(bestes, -res.fun + bu[t])
    # Verzicht: alle Linien abgeschreckt
    A, b = [np.ones(n)], [teams]
    for o in range(n):
        r = np.zeros(n)
        r[o] = -gu[o] if art == "immer_wahr" else gk[o] - gu[o]
        A.append(r); b.append(-gu[o])
    res = linprog(np.zeros(n), A_ub=np.array(A), b_ub=np.array(b), bounds=[(0, 1)] * n, method="highs")
    if res.status == 0:
        bestes = max(bestes, 0.0)
    return float(bestes)


# --- Zufallsspiele der Tests und der README ------------------------------------------------------------------------------------------------

def gewinne(i, n=5):
    """Fahrkarten-Zufallsspiel i: n Gewinne gleichverteilt von 2 bis 10 Euro (SplitMix64, Zufalls-Seed 7000 + i)."""
    rng = kan_rng.SplitMix64(7000 + i)
    return np.array([2.0 + 8.0 * rng.random() for _ in range(n)])


def lehrbuchspiel(i, n=5):
    """Lehrbuch-Zufallsspiel i: vier Auszahlungen je Linie unabhängig (Betreiber 1 bis 10 / -10 bis -1, Gegner -10 bis -1 / 1 bis 10)."""
    rng = kan_rng.SplitMix64(9000 + i)
    werte = np.array([[1.0 + 9.0 * rng.random() for _ in range(4)] for _ in range(n)])
    return werte[:, 0], -werte[:, 1], -werte[:, 2], werte[:, 3]
