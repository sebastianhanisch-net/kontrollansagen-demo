"""Kennzahlen und Verdikte (reine Funktionen: die App ruft getattr(st, Art)(Text))."""

from dataclasses import dataclass

import numpy as np

import kan_ansage as AN
import kan_constants as C
import kan_plan as P


def komma(x, stellen=2):
    """Zahl mit Dezimalkomma und echtem Minuszeichen; „−0,00“ gibt es nicht."""
    text = f"{x:.{stellen}f}"
    if float(text) == 0.0:
        text = text.lstrip("-")
    return text.replace(".", ",").replace("-", "−")


def tausender(n):
    return f"{n:,}".replace(",", ".")


def prozent(x):
    """Anteil (0..1) als ganze Prozentzahl."""
    return f"{100 * x:.0f} %"


def theta_von(folge):
    return C.THETA if folge else 0.0


@dataclass(frozen=True)
class Ergebnis:
    theta: float
    bluff: int                 # Regler in Prozent der Höchstmenge
    ohne: float                # Lehrbuch-Plan ohne Ansage
    ohne_linie: int            # Linie, die der Gegner dann wählt
    ohne_z: np.ndarray
    regel: AN.Regel
    team: float                # ein Team mehr, ohne Ansage

    @property
    def gewinn(self):
        return self.regel.wert - self.ohne

    @property
    def team_gewinn(self):
        return self.team - self.ohne


def analyse(bluff, folge=True):
    theta = theta_von(folge)
    g = np.array(C.GEWINN, dtype=float)
    ohne, z, _, linie = P.lehrbuchplan(g, C.STRAFE, theta, C.TEAMS)
    team = P.lehrbuchplan(g, C.STRAFE, theta, C.TEAMS + 1)[0]
    regel = AN.regel(g, C.STRAFE, theta, bluff / 100.0, C.TEAMS)
    return Ergebnis(theta, int(bluff), ohne, linie, z, regel, team)


def kurve(folge=True, schritt=1.0):
    """Stützpunkte (Bluffs in Prozent, Betreiberwert) der Kurve bis zur Höchstmenge."""
    g = np.array(C.GEWINN, dtype=float)
    theta = theta_von(folge)
    return [(x, AN.regel(g, C.STRAFE, theta, x / 100.0, C.TEAMS).wert) for x in np.arange(0.0, 100.0 + schritt / 2, schritt)]


def schwelle_ohne(folge=True):
    """Bluffmenge (Anteil der Höchstmenge), ab der die Ansage nicht mehr schadet; ohne Folgeschaden erst an der Höchstmenge selbst."""
    g = np.array(C.GEWINN, dtype=float)
    theta = theta_von(folge)
    ohne = P.lehrbuchplan(g, C.STRAFE, theta, C.TEAMS)[0]
    if theta <= 0:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mitte = (lo + hi) / 2
        if AN.regel(g, C.STRAFE, theta, mitte, C.TEAMS).wert > ohne:
            hi = mitte
        else:
            lo = mitte
    return hi


def verdict_regel(wert, ohne, team_gewinn, bluff, theta, schwelle):
    """Verdikt der Ansicht „Die Ansageregel“. bluff in Prozent, schwelle als Anteil (0..1)."""
    diff = wert - ohne
    if bluff > 100:
        zusatz = " Ohne Folgeschaden wäre auch mit geglaubter Ansage kein Gewinn möglich." if theta <= 0 else ""
        return "warning", (f"**Die Ansage wird nicht mehr geglaubt.** Bei {bluff} % der Höchstmenge lohnt sich die Schwarzfahrt auch nach einer Ansage. "
                           f"Der Wert fällt auf den ohne Ansage: **{komma(ohne)} Euro** je Tag.{zusatz}")
    if theta <= 0:
        if bluff == 100:
            return "info", (f"**Kein Gewinn möglich.** Ohne Folgeschaden verliert der Betreiber genau das, was der Gegner gewinnt, und dem Gegner ist "
                            f"jede Linie mit Ansage so viel wert wie ohne: **{komma(wert)} Euro** je Tag, wie ohne Ansage.")
        return "warning", (f"**Kein Gewinn möglich, und zu wenige Bluffs schaden:** {komma(wert)} statt {komma(ohne)} Euro je Tag ohne Ansage.")
    if diff < -1e-9:
        return "warning", (f"**Schlechter als ohne Ansage:** {komma(wert)} statt {komma(ohne)} Euro je Tag. Bei so wenigen Bluffs ist Stille häufiger, "
                           f"und Stille heißt sicher „keine Kontrolle“. Erst ab etwa {komma(100 * schwelle, 1)} % der Höchstmenge schadet die Ansage hier nicht mehr.")
    if diff <= 1e-9:
        return "info", f"**Gleich wie ohne Ansage:** {komma(wert)} Euro je Tag."
    ende = (" Mehr geht mit dieser Regel nicht: Schon bei mehr Bluffs wird die Ansage nicht mehr geglaubt." if bluff == 100
            else " An der Höchstmenge (100 %) wäre der Gewinn größer.")
    return "success", (f"**Besser als ohne Ansage:** {komma(wert)} statt {komma(ohne)} Euro je Tag, also **+{komma(diff)} Euro** ohne ein zusätzliches Team. "
                       f"Ein zweites Team brächte ohne Ansage +{komma(team_gewinn)} Euro.{ende}")


def verdict_tage(wert, vorsichtig, tage, bluff):
    """Verdikt des Reiters „Der Gegner zählt nur“: die Regel gegen den vorsichtigen Plan ohne Ansage."""
    diff = wert - vorsichtig
    kopf = f"Nach {tausender(tage)} beobachteten Tagen bringt die Regel mit {bluff} % Bluffs **{komma(wert)} Euro** je Tag"
    if diff > C.GLEICHAUF:
        return "success", f"{kopf}, **{komma(diff)} Euro mehr** als der vorsichtige Plan ohne Ansage ({komma(vorsichtig)})."
    if diff >= -C.GLEICHAUF:
        return "info", f"{kopf}, **gleichauf** mit dem vorsichtigen Plan ohne Ansage ({komma(vorsichtig)}). Gewonnen ist damit nichts."
    return "warning", f"{kopf} und liegt damit **unter** dem vorsichtigen Plan ohne Ansage ({komma(vorsichtig)})."


def satz_zuschnitt(tage, ohne, mit):
    """Der Vergleich, bei dem beide Seiten auf N zugeschnitten sind: bester gefundener Plan ohne und mit Ansage."""
    return (f"**Wer die Zahl der Tage kennt, kann es auch ohne Ansage besser** als mit dem vorsichtigen Plan: Bei {tausender(tage)} Tagen bringt der beste "
            f"gefundene Plan ohne Ansage **{komma(ohne)} Euro** je Tag. Sucht man ebenso mit Ansage (Kontrollen und Bluffs je Linie frei, oder nur die "
            f"Bluffmenge), sind es **{komma(mit)} Euro**; der Vorsprung der Ansage ist dann **{komma(round(mit, 2) - round(ohne, 2))} Euro**.")


def verdict_alle(wert_alle, ohne, ohne_bluffs):
    """Satz zur Voraussetzung „nur eine Ansage“: was passiert, wenn er alle sieht."""
    vergleich = []
    if wert_alle < ohne - 1e-9:
        vergleich.append(f"schlechter als ohne Ansage ({komma(ohne)})")
    if wert_alle < ohne_bluffs - 1e-9:
        vergleich.append(f"schlechter als ohne Bluffs ({komma(ohne_bluffs)})")
    ende = ": " + " und ".join(vergleich) if vergleich else ""
    return f"Der Betreiber erhält dann {komma(wert_alle)} Euro je Tag{ende}."
