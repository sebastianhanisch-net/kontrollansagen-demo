"""PDF-Bericht der aktuellen Regel (fpdf2, Standardschrift). Erst auf Klick erzeugt."""

from fpdf import FPDF

# Zeichen, die die Standardschrift (Latin-1) nicht kennt
ERSATZ = {"→": "->", "≤": "<=", "−": "-", "–": "-", "„": '"', "“": '"', "×": "x", "…": "...", "θ": "theta", "\u00a0": " "}


def latin1(text: str) -> str:
    for alt, neu in ERSATZ.items():
        text = text.replace(alt, neu)
    return text.encode("latin-1", "replace").decode("latin-1")


def bericht(titel: str, zeilen: list, kopf: list, tabelle: list, verdikte: list) -> bytes:
    """zeilen: (Bezeichnung, Wert); kopf/tabelle: Spaltenköpfe und Zeilen der Linientabelle; verdikte: Texte (Fettdruck wird entfernt)."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, latin1(titel), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for name, wert in zeilen:
        pdf.multi_cell(0, 6, latin1(f"{name}: {wert}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    breite = pdf.epw / len(kopf)
    pdf.set_font("Helvetica", "B", 10)
    for feld in kopf:
        pdf.cell(breite, 7, latin1(feld), border=1)
    pdf.ln()
    pdf.set_font("Helvetica", "", 10)
    for zeile in tabelle:
        for feld in zeile:
            pdf.cell(breite, 6, latin1(str(feld)), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 11)
    for text in verdikte:
        pdf.multi_cell(0, 6, latin1(text.replace("**", "")), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
    pdf.ln(3)
    pdf.set_font("Helvetica", "I", 9)
    pdf.multi_cell(0, 5, latin1("Demo von Sebastian Hanisch, sebastianhanisch.net. Erfundenes Beispiel; die Zahlen gelten nur unter den in der Demo genannten "
                                "Voraussetzungen, vor allem: Der Gegner erfährt nur die Ansage der gewählten Linie und wechselt danach nicht mehr."),
                   new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
