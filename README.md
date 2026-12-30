# Ansagen, die auch als Bluff abschrecken – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-kontrollansagen-demo.streamlit.app/)**

Teil der Reihe „Kontrollen gegen Beobachter“ in der „Konzepte“-Reihe für die Website „Sebastian Hanisch – Operations Research und Machine Learning“. Vehikel: eine **Fahrkartenkontrolle** mit fünf Linien und **einem Kontrollteam**; ein **Gegner** (jemand, der ohne Fahrkarte fahren will) wählt je Tag eine Linie und darf verzichten.

In den Nachbardemos legt der Betreiber nur Wahrscheinlichkeiten fest ([Nicht jeder Plan ist erlaubt](https://sebastianhanisch-kontrollplaene-demo.streamlit.app), [Streifen im Netz](https://sebastianhanisch-streifen-im-netz-demo.streamlit.app), [Verschiedene Gegner](https://sebastianhanisch-gegnertypen-demo.streamlit.app), [Nur wenige Tage gesehen](https://sebastianhanisch-wenige-tage-beobachtet-demo.streamlit.app)). Hier darf er zusätzlich **ansagen**, auch wenn niemand kontrolliert. Die Wurzel der Reihe ist das [Kontrollspiel](https://sebastianhanisch-kontrollspiel-demo.streamlit.app).

Repos: [kontrollplaene-demo](https://github.com/sebastianhanisch-net/kontrollplaene-demo), [streifen-im-netz-demo](https://github.com/sebastianhanisch-net/streifen-im-netz-demo), [gegnertypen-demo](https://github.com/sebastianhanisch-net/gegnertypen-demo), [wenige-tage-beobachtet-demo](https://github.com/sebastianhanisch-net/wenige-tage-beobachtet-demo), [kontrollansagen-demo](https://github.com/sebastianhanisch-net/kontrollansagen-demo).

## Kernfrage

*Was ist es wert, Kontrollen anzusagen, wenn eine Ansage nicht immer stimmen muss?*

Im Beispiel (fünf Linien mit 9, 7, 5, 4 und 2 Euro Gewinn, ein Team, Strafe 10 Euro, Folgeschaden 0,5) steigt der Betreiberwert von −3,74 auf −3,03 Euro je Tag, ohne ein Team mehr: Jede Kontrolle wird angesagt, und dazu kommen so viele Bluffs, dass sich die Schwarzfahrt nach einer Ansage gerade nicht mehr lohnt. Wer jede Kontrolle ansagt und **nie** blufft, fällt auf −6,61.

**Voraussetzungen:** Der Gegner kennt Kontrollwahrscheinlichkeiten und Ansageregel genau. Er wählt die Linie, erfährt **dann nur die Ansage dieser Linie**, kann noch verzichten, aber **nicht mehr auf eine andere Linie wechseln**. Der Betreiber legt die Regel vorher fest und hält sich daran; bei Gleichstand entscheidet der Gegner zugunsten des Betreibers. Ein zweites Team brächte im Beispiel weit mehr (+3,74 statt +0,71 Euro).

Sieht er vor der Tat die Ansagen **aller** Linien, fällt der Betreiber bei unveränderter Regel und je Linie unabhängig gezogenen Bluffs auf −9,12: schlechter als ohne Ansage (−3,74) und als ohne Bluffs (−6,61).

## Modell

Je Linie: Gewinn g, Strafe s, Folgeschaden θ. Betreiber: kontrolliert +s, sonst −(1+θ)·g. Gegner: kontrolliert −s, sonst +g. Verzicht: beide 0. Der Wert ist der Betreiberwert in Euro je Tag.

**Ansageregel** (Xu u. a. 2015): z = Kontrollwahrscheinlichkeit, p = Anteil der Tage „kontrolliert und angesagt“, q = Anteil „nicht kontrolliert und angesagt“ (Bluff). Die Schwarzfahrt lohnt nach der Ansage nicht, wenn −s·p + g·q ≤ 0. In der besten Regel ist p = z und q = q* = z·s/g, die **Höchstmenge**. Stille heißt dann sicher „keine Kontrolle“, der Gegnerwert bleibt wie ohne Ansage, und der Gewinn ist θ·s·z der angegriffenen Linie. Der Regler „Bluffs“ setzt q = β·z·s/g; die Kontrollwahrscheinlichkeiten werden für jedes β neu geplant (Niveaugleichung). Formeln im Expander „📐 Mathematische Formulierung“ der App.

**Zählender Gegner** (zweiter Reiter): Er sieht N Tage, an jedem genau eine kontrollierte Linie und je Linie Ansage oder Stille; Tage unabhängig, Bluffs je Linie unabhängig. Er zählt je Linie h = Tage „Ansage und Kontrolle“, b = Tage „Ansage ohne Kontrolle“, ohne Vorwissen. Geschätzter Wert ((N−h−b)·g + max(0, g·b − s·h))/N; nach einer Ansage fährt er schwarz, wenn g·b > s·h. Er wählt die Linie mit dem größten Wert. Gleichstände entscheidet er zugunsten des Betreibers (höchster voller Betreiberwert der Linie, dann die frühere Linie). Hat er an einer Linie nie eine Ansage gesehen, glaubt er ihr; das ist eine Festlegung. Derselbe Schätzer wie in der Demo „Nur wenige Tage gesehen“.

## Befunde

### Kontrollen und Ansagen im Beispiel (100 % Bluffs, Folgeschaden 0,5)

| Linie | A | B | C | D | E |
|---|---|---|---|---|---|
| Kontrolle (% der Tage) | 36,7 | 29,3 | 19,9 | 14,1 | 0,0 |
| Bluff (% der Tage) | 40,8 | 41,8 | 39,7 | 35,3 | 0,0 |
| Ansage (% der Tage) | 77,5 | 71,1 | 59,6 | 49,5 | 0,0 |
| Anteil der Bluffs an den Ansagen (%) | 53 | 59 | 67 | 71 | – |

Über alle Ansagen sind 61 % Bluffs.

### Bluffmenge (Kontrollen je Punkt neu geplant)

| Bluffs in % der Höchstmenge | 0 | 25 | 50 | 75 | 80 | 90 | 100 | über 100 |
|---|---|---|---|---|---|---|---|---|
| Betreiberwert (Euro je Tag) | −6,61 | −5,64 | −4,80 | −3,93 | −3,75 | −3,39 | −3,03 | −3,74 |

Unter rund 80,3 % der Höchstmenge ist die Ansage schlechter als keine (bei 80 % knapp: −3,75 statt −3,74). Über 100 % fährt er auch nach der Ansage schwarz: Der Wert fällt in einer Stufe auf den ohne Ansage. Schon bei 99 % (strikt abschreckend) sind es −3,07. Ohne Folgeschaden (θ = 0) gibt es keinen Gewinn: −2,02 mit wie ohne Ansage, ohne Bluffs −4,41.

### 100 Zufallsspiele (fünf Linien mit Gewinnen von 2 bis 10 Euro, ein Team, Strafe 10, θ = 0,5; SplitMix64)

| Mittel über 100 Spiele | ohne Ansage | mit Bluffs bis zur Grenze | jede Kontrolle ansagen, nie bluffen | zweites Team ohne Ansage |
|---|---|---|---|---|
| Betreiberwert | −4,28 | −3,84 | −7,14 | −0,40 |

Der Gewinn der Ansage (0,44 Euro im Mittel) ist in 100 von 100 Spielen genau θ·s·z der angegriffenen Linie. In 100 Lehrbuch-Spielen mit vier unabhängig gezogenen Auszahlungen je Linie (je 1 bis 10 Euro Gewinn bzw. Verlust; ein Team, Verzicht möglich) gewinnt die Ansage in nur 11 Spielen, in 8 davon mehr als 0,05 Euro.

### Der zählende Gegner (Messung: je Feld 200.000 simulierte Beobachtungen, θ = 0,5)

Die vorgerechnete Tabelle liegt in `data/kan_tabelle.json`. Vergleichsgröße ist der **vorsichtige Plan** ohne Ansage (−4,22 Euro): Er sichert auf jeder Linie mindestens diesen Wert, gleich was der Gegner gesehen hat.

| Plan | N = 10 | 100 | 1.000 | 10.000 |
|---|---|---|---|---|
| Lehrbuch-Plan ohne Ansage (verspricht −3,74) | −4,37 | −4,37 | −4,37 | −4,38 |
| Bluffs 100 % | −4,22 | −4,24 | −4,25 | −4,25 |
| Bluffs 95 % | −4,19 | −4,13 | −3,83 | −3,27 |
| Bluffs 90 % | −4,16 | −4,03 | −3,59 | −3,39 |
| Bluffs 75 % | −4,16 | −4,03 | −3,93 | −3,93 |
| Bluffs 50 % | −4,48 | −4,78 | −4,80 | −4,80 |

An der Grenze (100 %) ist bei den gemessenen 10 bis 10.000 Tagen gegenüber dem vorsichtigen Plan nichts gewonnen: Er fährt in rund 9 von 10 Beobachtungen trotz Ansage schwarz, auch nach 10.000 Tagen, und der Wert liegt knapp unter dem vorsichtigen Plan. Für eine fest vorgegebene Linie wäre es etwa die Hälfte; erst die Linienwahl macht daraus rund 90 %. Mit 10 % weniger Bluffs als möglich sind es nach 100 Tagen −4,03, nach 1.000 Tagen −3,59.

Bei N = 10, exakt gerechnet, sind es −4,22 (100 %) und −4,16 (90 %); entschiede der Gegner Gleichstände gegen den Betreiber, −4,25 und −4,19. Die Festlegung „einer nie gesehenen Ansage glaubt er“ zählt bei sehr wenigen Tagen (bei einem Tag −4,10 statt −4,73 mit der anderen Festlegung), bei 10 Tagen um weniger als 0,002.

### Mit und ohne Ansage je auf N zugeschnitten (Messung, Beispiel)

Wer die Zahl der Tage N kennt, kann auch **ohne** Ansage mehr herausholen als mit dem vorsichtigen Plan. Gesucht wurde je N eine Zufallssuche über die Pläne (ohne Ansage: Kontrollwahrscheinlichkeiten; mit Ansage: Kontrollen und Bluffs je Linie, oder nur die Bluffmenge; `tools/kan_erzeugen.py`). Es sind **beste gefundene Werte**, keine Optima.

| N | 10 | 100 | 1.000 | 10.000 |
|---|---|---|---|---|
| ohne Ansage, auf N zugeschnitten | −4,20 | −4,21 | −4,09 | −3,92 |
| mit Ansage, auf N zugeschnitten | −4,04 | −3,94 | −3,57 | −3,27 |
| Vorsprung der Ansage | 0,16 | 0,27 | 0,52 | 0,65 |

## Ehrliche Grenzen

- Der Gegner hört die Ansage **nach** der Linienwahl und **vor** der Tat, **nur die seiner Linie**, kann noch verzichten und nicht mehr wechseln. Fehlt eines davon, gelten die Zahlen mit Ansage nicht.
- **Sichtbare Anzeigen aller Linien** (Anzeigetafel, oder er darf sie nacheinander ansehen und frei wechseln): Weil mit einem Team genau eine Linie kontrolliert ist, verrät das ganze Bild mehr als eine Anzeige. Mit unveränderter Regel und unabhängig gezogenen Bluffs −9,12; an 14 % der Tage fährt er sogar auf einer angesagten Linie schwarz. Eine Regel für diesen Fall ist hier nicht gesucht.
- Die Bindung an die Regel ist angenommen. An einem einzelnen Tag lohnt es, anders anzusagen; wie der Gegner einen Regelbruch bemerkt, ist nicht modelliert.
- Gemeint ist mit „nie bluffen“ immer: **jede** Kontrolle ansagen. Darf der Betreiber wählen, welche Kontrolle er wahr ansagt, nützte das in 100 Zufallsspielen bei θ = 0,5 in keinem und bei θ = 1 in 28 (höchstens +0,35 Euro); in der App nicht gezeigt.
- Ein Gegner, eine Fahrt je Tag, ein Team, Linien ohne Fahrplan und Wege; Gewinne sind dem Betreiber bekannt. Alle Beträge sind erfunden.
- Beobachtung: nur rohe Häufigkeiten, einmalige Wahl nach N Tagen, Bluffs je Linie unabhängig; ein Gegner mit Vorwissen oder einer, der die Regel kennt und nur die Häufigkeit prüft, wurde nicht gemessen.
- Die Regel „weniger bluffen und die Kontrollen neu planen“ ist eine einfache Wahl, nicht der beste Plan gegen den zählenden Gegner (siehe die Tabelle der zugeschnittenen Pläne).
- TRUSTS (Fahrkartenkontrolle in Los Angeles; Yin u. a. 2012) rechnet ein anderes Spiel: viele Fahrgäste, jeder kauft eine Karte oder nicht, Nullsumme.

## Abgrenzung

- [Nur wenige Tage gesehen](https://sebastianhanisch-wenige-tage-beobachtet-demo.streamlit.app): derselbe Schätzer und derselbe vorsichtige Plan, aber ohne Ansagen.
- [Kontrollspiel](https://sebastianhanisch-kontrollspiel-demo.streamlit.app): Festlegung, Folgeschaden und Gleichstandsregel ohne Ansage.
- [Korreliertes Gleichgewicht](https://sebastianhanisch-korreliert-demo.streamlit.app): Dort empfiehlt ein Vermittler ohne eigenes Interesse Handlungen an alle. Hier informiert eine der beiden Seiten, um selbst besser dazustehen, und nur die andere.
- [Signale und Konventionen](https://sebastianhanisch-vorabsignale-demo.streamlit.app): unverbindliche Nachrichten, jeder darf lügen; dort legt sich niemand auf eine Regel fest.
- [Nullsummenspiel](https://sebastianhanisch-nullsummenspiel-demo.streamlit.app): Ohne Folgeschaden bringt die Ansage hier nichts.

## Literatur

H. Xu, Z. Rabinovich, S. Dughmi, M. Tambe: *Exploring Information Asymmetry in Two-Stage Security Games*, AAAI 2015, S. 1057–1063 (Konferenzfassung gelesen). Von dort: die Ansageregel, die Voraussetzungen (Bindung an die Regel, Gleichstand zugunsten des Verteidigers, der Gegner sieht vor Ort nicht, ob geschützt), Proposition 1 (mit Ansage je Ziel nie schlechter), Theorem 1 (strikter Gewinn nur unter einer Bedingung; in Nullsummenspielen nie) und Theorem 2 (der Angreifer steht weder besser noch schlechter). Die Größen im Beispiel, die Bluffmenge und das Verhalten gegen den zählenden Gegner sind hier selbst gerechnet; Neuheit wird nicht beansprucht.

Z. Yin, A. X. Jiang, M. P. Johnson, C. Kiekintveld, K. Leyton-Brown, T. Sandholm, M. Tambe, J. P. Sullivan: *TRUSTS: Scheduling Randomized Patrols for Fare Inspection in Transit Systems*, 2012 (in Teilen gelesen).

## Verifikation

175 Tests, unter anderem:

- **Handbeispiel** (zwei Linien, Gewinne 4 und 2, Strafe 2): Pläne, Bluffmengen, 90 % und 50 % Bluffs, ein beobachteter Tag (`tests/test_algorithm.py`).
- **Orakel** (`tests/test_oracle_kontrollansagen.py`): je angegriffener Linie ein lineares Programm (scipy) gegen die Niveaugleichung, ein Gitter ohne Löser, Aufzählung aller Tagesfolgen, eine zweite Fassung des zählenden Gegners, Simulation aller Anzeigen.
- **Zahlen:** `tests/test_claims.py` rechnet die Zahlen aus README und App nach. Was Messung ist (die Tabellen zum zählenden Gegner und zum gleichen Aufwand), wird aus `data/kan_tabelle.json` gelesen und stichprobenweise mit anderem Zufall bzw. exakt nachgerechnet (Bänder, keine Bitgleichheit).
- **Verdikte, Randfälle, Presets, Oberfläche, Layout:** reine Verdikt-Funktionen, jeder Regler an den Rändern, alle Wahlen des zweiten Reiters, Permalink, PDF.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `kan_constants.py` | Beispiel, Regler-Grenzen, Farben, Presets |
| `kan_plan.py` | Niveaugleichung: Lehrbuch- und vorsichtiger Plan |
| `kan_ansage.py` | Ansageregel, Bluffmenge, alle Anzeigen sichtbar |
| `kan_beobachtung.py` | Der zählende Gegner, exakte Summe für wenige Tage, Tabelle laden |
| `kan_evaluation.py` | Kennzahlen und Verdikte |
| `kan_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `kan_pdf_export.py` | PDF-Bericht |
| `kan_presets.py`, `kan_layout.py`, `kan_rng.py` | Permalink und Presets, fester Kopf, SplitMix64 |
| `data/kan_tabelle.json` | vorgerechnete Werte gegen den zählenden Gegner |
| `tools/kan_erzeugen.py` | Erzeuger der Tabelle (braucht scipy) |
| `modul_frisch.py` | lädt Hilfsmodule nach einem Update neu |
| `tests/` | siehe oben |

## Bewusst nicht umgesetzt

Eine Ansageregel für den Fall, dass alle Anzeigen sichtbar sind; mehrere Gegner oder Teams mit Wegen; ein Gegner mit Vorwissen oder wiederholtem Lernen; eine Wahl „welche Kontrolle wahr ansagen“ in der App.

## Lokal ausführen

```bash
python -m venv venv
venv\Scripts\activate          # Linux und macOS: source venv/bin/activate

pip install -r requirements.txt
streamlit run app.py --server.port 17835
```

Die vorgerechnete Tabelle neu erzeugen (etwa zehn Minuten):

```bash
pip install -r requirements-dev.txt
python tools/kan_erzeugen.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
