"""Einsatzplan ohne Ansage: die Niveaugleichung (nur numpy).

Betreiber: kontrolliert +Strafe, sonst -(1+theta)*g. Gegner: kontrolliert -Strafe, sonst +g. Verzicht: beide 0.
Der Lehrbuch-Plan drückt das höchste Niveau, das der Gegner irgendwo erreicht, so weit wie möglich: Auf jeder kontrollierten Linie ist
die Linie ihm gleich viel wert (U). Bei Gleichstand entscheidet er zugunsten des Betreibers."""

import numpy as np

TOL = 1e-7


def niveau(z, nenner, teams, untergrenze):
    """Löst Summe max(0, (z_t - U) / nenner_t) = teams nach U; gibt (U, c) mit c_t = max(0, (z_t - U) / nenner_t).

    untergrenze (Zahl oder None): Liegt schon dort die Summe höchstens bei `teams`, ist U = untergrenze (Kontrollen reichen)."""
    z = np.asarray(z, dtype=float)
    nenner = np.asarray(nenner, dtype=float)
    if untergrenze is not None and np.maximum(0.0, (z - untergrenze) / nenner).sum() <= teams + 1e-12:
        u = float(untergrenze)
    else:
        order = np.argsort(-z, kind="stable")
        u = None
        for anzahl in range(1, len(z) + 1):
            aktiv = order[:anzahl]
            kandidat = (np.sum(z[aktiv] / nenner[aktiv]) - teams) / np.sum(1.0 / nenner[aktiv])
            naechstes = z[order[anzahl]] if anzahl < len(z) else -np.inf
            if naechstes - 1e-12 <= kandidat <= z[aktiv].min() + 1e-12:
                u = float(kandidat)
                break
        if u is None:
            raise ValueError("kein Niveau gefunden")
    return u, np.clip((z - u) / nenner, 0.0, 1.0)


def betreiber_je_linie(g, s, theta, c):
    """Betreiberwert, wenn der Gegner die jeweilige Linie wählt (er kennt die Kontrollwahrscheinlichkeit c)."""
    g = np.asarray(g, dtype=float)
    return c * s - (1.0 - c) * (1.0 + theta) * g


def antwort(g, s, theta, c):
    """Beste Antwort des Gegners auf bekannte Kontrollwahrscheinlichkeiten: (Betreiberwert, Linie; -1 = Verzicht).

    Gleichstand (Abstand höchstens 1e-7) zugunsten des Betreibers; bei gleichem Betreiberwert die frühere Linie."""
    g = np.asarray(g, dtype=float)
    gegner = g - (g + s) * c
    betreiber = betreiber_je_linie(g, s, theta, c)
    bestes = max(float(gegner.max()), 0.0)
    kandidaten = [(round(float(betreiber[t]), 9), -t, t) for t in range(len(g)) if gegner[t] >= bestes - TOL]
    if bestes <= TOL:
        kandidaten.append((0.0, -len(g), -1))
    _, _, t = max(kandidaten)
    return (0.0 if t < 0 else float(betreiber[t])), t


def lehrbuchplan(g, s, theta, teams=1):
    """(Betreiberwert, c, Niveau U des Gegners, gewählte Linie) für den Plan, der den Gegnerwert minimiert."""
    g = np.asarray(g, dtype=float)
    u, c = niveau(g, g + s, teams, 0.0)
    wert, t = antwort(g, s, theta, c)
    return wert, c, u, t


def vorsichtiger_plan(g, s, theta, teams=1):
    """(Wert v, c): größtes v, sodass der Betreiber auf jeder Linie mindestens v erhält; unabhängig davon, was der Gegner weiß."""
    a = (1.0 + theta) * np.asarray(g, dtype=float)
    u, c = niveau(a, s + a, teams, None)
    return -u, c
