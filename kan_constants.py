"""Feste Annahmen, Regler-Grenzen, Farben und Presets."""

# Das Beispiel: fünf Linien, ein Kontrollteam (gleich in den Demos dieser Reihe)
LINIEN = ("A", "B", "C", "D", "E")
GEWINN = (9, 7, 5, 4, 2)          # Euro, die eine unkontrollierte Schwarzfahrt auf der Linie bringt
STRAFE = 10                       # Euro
TEAMS = 1
THETA = 0.5                       # Folgeschaden: zusätzlicher Verlust je Euro Gewinn (Nachahmer); 0 = Nullsumme

# Regler der Ansicht „Die Ansageregel“: Bluffs in Prozent der Höchstmenge
BLUFF_MIN, BLUFF_MAX, BLUFF_STEP, DEFAULT_BLUFF = 0, 125, 5, 100
DEFAULT_FOLGE = True              # Schalter Folgeschaden

# Regler der Ansicht „Der Gegner zählt nur“ (dort immer Folgeschaden THETA)
TAGE_WAHL = (10, 100, 1000, 10000)
DEFAULT_TAGE = 1000
BLUFF_TAB_WAHL = (50, 75, 90, 95, 100)
DEFAULT_BLUFF_TAB = 100
TAGE_KURVE = (10, 30, 100, 300, 1000, 3000, 10000)   # Stützstellen der vorgerechneten Kurve

# Verdikt-Schwelle im Reiter: Abstände bis hierhin (Euro je Tag) heißen „gleichauf“ (die Tabelle ist simuliert)
GLEICHAUF = 0.01

COLOR_REGEL = "#2F6B65"
COLOR_OHNE = "#9a6b1f"
COLOR_NICHT_GEGLAUBT = "#b0413e"
COLOR_GRAU = "rgba(128,128,128,0.9)"

PRESETS = {
    "Bluffen bis zur Grenze": {"bluff": 100, "folge": True},
    "Ohne Bluffs": {"bluff": 0, "folge": True},
    "Zu viel geblufft": {"bluff": 110, "folge": True},
    "Nullsumme": {"bluff": 100, "folge": False},
}
PRESET_HELP = {
    "Bluffen bis zur Grenze": "100 % Bluffs, Folgeschaden 0,5: so viele Bluffs, dass sich die Schwarzfahrt nach einer Ansage gerade nicht mehr lohnt.",
    "Ohne Bluffs": "0 % Bluffs: Angesagt wird genau dann, wenn kontrolliert wird. Stille verrät dem Gegner jede freie Linie.",
    "Zu viel geblufft": "110 % Bluffs: Der Gegner fährt auch nach einer Ansage schwarz.",
    "Nullsumme": "Ohne Folgeschaden verliert der Betreiber genau das, was der Gegner gewinnt. 100 % Bluffs.",
}
