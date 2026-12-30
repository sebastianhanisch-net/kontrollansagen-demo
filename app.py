"""Ansagen, die auch als Bluff abschrecken - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Ein Kontrollteam, fünf Linien: Was ist es wert, Kontrollen anzusagen, wenn eine Ansage nicht immer stimmen muss? Die Ansageregel stammt von
Xu, Rabinovich, Dughmi und Tambe (2015). Alles im Hauptbild ist eine Formel und wird live gerechnet; die Werte gegen einen Gegner, der nur
Tage zählt, sind vorgerechnet (data/kan_tabelle.json, Erzeuger tools/kan_erzeugen.py).

Lauffähig mit: streamlit run app.py
"""

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")       # ein BLAS-Thread vor dem ersten numpy-Import: gleiche Rundung auf jedem Rechner
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import numpy as np
import streamlit as st

import kan_ansage as AN
import kan_beobachtung as B
import kan_constants as C
import kan_evaluation as ev
import kan_plan as P
from kan_layout import dunkles_design, kopf_css
from kan_pdf_export import bericht
from kan_presets import (
    init_session_state_defaults,
    load_permalink_settings,
    sidebar_presets,
    sync_query_params,
)
from kan_visualization import build_bluffkurve, build_tagekurve

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Ansagen, die auch als Bluff abschrecken – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _ergebnis(bluff, folge):
    return ev.analyse(bluff, folge)


@st.cache_data(show_spinner=False)
def _kurve(folge):
    return ev.kurve(folge), ev.schwelle_ohne(folge)


@st.cache_data(show_spinner=False)
def _alle_anzeigen(folge):
    """Regel mit 100 % Bluffs, aber der Gegner sieht alle Anzeigen: (Wert, Anteil Tage mit Angriff auf eine angesagte Linie), ohne Ansage, ohne Bluffs."""
    g = np.array(C.GEWINN, dtype=float)
    theta = ev.theta_von(folge)
    r = AN.regel(g, C.STRAFE, theta, 1.0)
    return AN.alle_anzeigen(g, C.STRAFE, theta, r.z, r.q), P.lehrbuchplan(g, C.STRAFE, theta)[0], AN.regel(g, C.STRAFE, theta, 0.0).wert


@st.cache_data(show_spinner=False)
def _tabelle():
    return B.lade_tabelle()


@st.cache_data(show_spinner=False)
def _vorsichtig():
    return P.vorsichtiger_plan(np.array(C.GEWINN, dtype=float), C.STRAFE, C.THETA)[0]


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in kan_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("📢 Ansagen, die auch als Bluff abschrecken")
st.markdown(
    """
Was ist es wert, Kontrollen **anzusagen**, wenn eine Ansage nicht immer stimmen muss? Ein Verkehrsbetrieb hat **ein Kontrollteam** für fünf Linien. Ein **Gegner**
(jemand, der ohne Fahrkarte fahren will) wählt eine Linie und findet dort eine Anzeige: **Ansage** oder nichts. Angesagt wird jede Kontrolle, und manchmal auch ohne Team (**Bluff**).

**Voraussetzung für alles hier:** Er erfährt **nur die Ansage der gewählten Linie**, kann dann noch verzichten, aber **nicht mehr auf eine andere Linie wechseln**.

Weiter unten: die **Kernfrage**, ein Reiter über einen Gegner, der nur Tage zählt, **Wo die Annahmen enden** und die **Mathematische Formulierung**.
"""
)

with st.expander("So funktioniert die Ansage", expanded=True):
    st.markdown(
        """
1. Der Betreiber legt vorab fest, wie oft jede Linie kontrolliert wird (**Kontrollwahrscheinlichkeit**) und wann angesagt wird: bei **jeder** Kontrolle, dazu an einem Teil der Tage ohne Team (**Bluff**). Er hält sich daran.
2. Der Gegner kennt die Kontrollwahrscheinlichkeiten und die Ansageregel genau. Er wählt **eine** Linie.
3. Erst jetzt sieht er die Anzeige, **nur die dieser Linie**. Er fährt schwarz oder verzichtet. **Wechseln kann er nicht mehr.**
4. Warum das wirkt: Nach einer Ansage weiß er nicht, ob wirklich ein Team da ist. Stecken hinter genug Ansagen echte Teams, lohnt das Risiko nicht, und er verzichtet. Bleibt es still, ist sicher frei.

Verlust des Betreibers bei einer unkontrollierten Schwarzfahrt: der Gewinn des Gegners, bei Folgeschaden 0,5 zusätzlich die Hälfte davon (Nachahmer). Erwischt er ihn, erhält er die Strafe von 10 Euro.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.caption("Für die Ansicht „Die Ansageregel“. Der Reiter „Der Gegner zählt nur“ hat eigene Regler.")
    bluff = st.slider("Bluffs (% der Höchstmenge)", C.BLUFF_MIN, C.BLUFF_MAX, step=C.BLUFF_STEP, key="bluff_slider",
                      help="100 % = so oft, dass sich die Schwarzfahrt nach einer Ansage gerade nicht mehr lohnt. 0 % = angesagt wird nur, wenn ein Team da ist.")
    folge = st.toggle("Folgeschaden 0,5", key="folge_toggle",
                      help="An: Jede unkontrollierte Schwarzfahrt kostet den Betreiber zusätzlich die Hälfte des Gewinns (Nachahmer). Aus: Nullsumme.")

e = _ergebnis(int(bluff), bool(folge))
punkte, schwelle = _kurve(bool(folge))
art, text = ev.verdict_regel(e.regel.wert, e.ohne, e.team_gewinn, e.bluff, e.theta, schwelle)
linien_zeilen = [
    (C.LINIEN[t], f"{C.GEWINN[t]} Euro", f"{ev.komma(100 * e.regel.z[t], 1)} %", f"{ev.komma(100 * e.regel.ansage[t], 1)} %", f"{ev.komma(100 * e.regel.q[t], 1)} %")
    for t in range(len(C.LINIEN))
]
KOPF_TABELLE = ("Linie", "Gewinn", "Kontrolle", "Ansage", "davon Bluff")

regel_tab, zaehl_tab = st.tabs(["📢 Die Ansageregel", "👁️ Der Gegner zählt nur"])

# --- Hauptansicht ------------------------------------------------------------------------------------------------------------------------

with regel_tab:
    st.markdown("## 🎯 Ergebnis")
    st.caption("Betreiberwert in Euro je Tag: höher ist besser, negativ heißt Verlust. Der Gegner kennt hier Kontrollwahrscheinlichkeiten und Regel genau.")
    m1, m2, m3 = st.columns(3)
    m1.metric("Ohne Ansage", f"{ev.komma(e.ohne)} Euro", help="Bester Einsatzplan ohne Ansagen; der Gegner kennt die Kontrollwahrscheinlichkeiten.")
    gleich = abs(e.gewinn) <= 1e-9
    m2.metric("Mit dieser Regel", f"{ev.komma(e.regel.wert)} Euro",
              delta=None if gleich else f"{ev.komma(e.gewinn)} Euro".replace("−", "-"), delta_color="normal")
    m3.metric("Ein Team mehr, ohne Ansage", f"{ev.komma(e.team)} Euro", delta=f"{ev.komma(e.team_gewinn)} Euro".replace("−", "-"), delta_color="normal")
    st.plotly_chart(build_bluffkurve(punkte, e.ohne, e.bluff, e.regel.wert), width="stretch", key="bild_bluffs")
    st.caption("Für jede Bluffmenge werden die Kontrollen neu geplant. Bei genau 100 % ist der Gegner nach der Ansage unentschieden; gerechnet ist, dass er dann verzichtet. "
               "Über 100 % fährt er auch nach einer Ansage schwarz: Der Wert fällt in einer Stufe auf den ohne Ansage.")
    pdf_bereich = st.container()

    st.markdown("### Die fünf Linien")
    st.markdown("| " + " | ".join(KOPF_TABELLE) + " |\n|" + "---|" * len(KOPF_TABELLE) + "\n" + "\n".join("| " + " | ".join(z) + " |" for z in linien_zeilen))
    anteile = ", ".join(f"{C.LINIEN[t]} {ev.prozent(e.regel.bluff_an_ansagen[t])}" for t in range(len(C.LINIEN)) if e.regel.ansage[t] > 0)
    st.caption("Kontrolle, Ansage und Bluff in Prozent aller Tage. Anteil der Bluffs unter den Ansagen je Linie: " + anteile + ". "
               f"Jede kontrollierte Linie ist dem Gegner gleich viel wert ({ev.komma(e.regel.gegnerwert)} Euro).")

    st.markdown("## ❓ Kernfrage: Was bringt die Ansage ohne ein zusätzliches Team?")
    getattr(st, art)(text)
    st.caption("Gilt nur, wenn der Gegner allein die Ansage seiner Linie erfährt, danach nicht wechselt und der Betreiber sich an die Regel hält.")

# --- Reiter: der zählende Gegner -------------------------------------------------------------------------------------------------------------

with zaehl_tab:
    st.subheader("🔬 Was, wenn der Gegner nur Tage zählt?")
    st.markdown(
        """
Jetzt kennt er weder die Kontrollwahrscheinlichkeiten noch die Regel. Er hat **N Tage** beobachtet, je Linie gezählt, wie oft eine Ansage stimmte und wie oft sie ein Bluff war, und wählt
**einmal** die Linie, die ihm am besten erscheint. Nach der Ansage fährt er schwarz, wenn das nach seiner Zählung lohnt (eine nie gesehene Ansage glaubt er). Derselbe Schätzer wie in
[Nur wenige Tage gesehen](https://sebastianhanisch-wenige-tage-beobachtet-demo.streamlit.app). Auch hier: nur die Ansage seiner Linie, kein Wechsel.
        """
    )
    st.caption("Gerechnet mit Folgeschaden 0,5. Vorgerechnet (je Feld 200.000 simulierte Beobachtungen), nicht live.")
    links, rechts = st.columns(2)
    with links:
        tage = st.select_slider("Beobachtete Tage", options=list(C.TAGE_WAHL), format_func=ev.tausender, key="tage_wahl")
    with rechts:
        bluff_tab = st.select_slider("Bluffs in diesem Reiter (% der Höchstmenge)", options=list(C.BLUFF_TAB_WAHL), format_func=lambda x: f"{x} %", key="bluff_tab")
    daten = _tabelle()
    reihe = daten["regel"][str(bluff_tab)]
    zelle = reihe[str(tage)]
    vorsichtig = _vorsichtig()
    modell = AN.regel(np.array(C.GEWINN, dtype=float), C.STRAFE, C.THETA, bluff_tab / 100.0).wert
    k1, k2, k3 = st.columns(3)
    k1.metric("Gegen den zählenden Gegner", f"{ev.komma(zelle['wert'])} Euro",
              delta=f"{ev.komma(zelle['wert'] - vorsichtig)} Euro".replace("−", "-"), delta_color="normal",
              help="Betreiberwert je Tag, wenn der Gegner nur zählt. Der Pfeil zeigt den Abstand zum vorsichtigen Plan ohne Ansage.")
    k2.metric("Wenn er die Regel kennt", f"{ev.komma(modell)} Euro", help="Der Wert aus der Ansicht „Die Ansageregel“ für diese Bluffmenge.")
    k3.metric("Schwarzfahrt trotz Ansage", ev.prozent(zelle["fahrt"]),
              help="Anteil der Beobachtungsfolgen, nach denen er auf seiner gewählten Linie auch dann schwarzfährt, wenn dort eine Ansage kommt.")
    alle_werte = [z["wert"] for r in daten["regel"].values() for z in r.values()] + [vorsichtig]
    bereich = (min(alle_werte) - 0.15, max(alle_werte) + 0.2)
    st.plotly_chart(build_tagekurve(C.TAGE_KURVE, [reihe[str(n)]["wert"] for n in C.TAGE_KURVE], vorsichtig, tage, bereich), width="stretch", key="bild_tage")
    st.caption("Der vorsichtige Plan sagt nichts an und setzt nichts darüber voraus, was der Gegner gesehen hat: Er sichert auf jeder Linie mindestens diesen Wert.")
    getattr(st, ev.verdict_tage(zelle["wert"], vorsichtig, tage, bluff_tab)[0])(ev.verdict_tage(zelle["wert"], vorsichtig, tage, bluff_tab)[1])
    if bluff_tab == 100:
        st.markdown(
            "**An der Grenze** ist er nach der Ansage in Wahrheit unentschieden; wer nur zählt, landet mal darüber, mal darunter. Für eine fest vorgegebene Linie wäre das etwa die Hälfte der "
            "Beobachtungen. Weil er aber die Linie wählt, die ihm gerade am meisten wert erscheint, und das oft eine ist, deren Ansage ihm unglaubwürdig vorkommt, fährt er weit öfter trotz Ansage schwarz."
        )
    fair = daten["suche"][str(tage)]
    st.markdown(ev.satz_zuschnitt(tage, fair["ohne"]["wert"], fair["mit"]["wert"]))
    st.caption("„Bester gefundener Wert“ einer Zufallssuche über die Pläne, kein bewiesenes Optimum; beide Pläne setzen voraus, dass der Betreiber N und die Zählweise des Gegners kennt.")
    with st.expander("Und der Lehrbuch-Plan ohne Ansage?"):
        lehr = daten["lehrbuch"]
        st.markdown(
            f"Der Lehrbuch-Plan ohne Ansage verspricht {ev.komma(P.lehrbuchplan(np.array(C.GEWINN, dtype=float), C.STRAFE, C.THETA)[0])} Euro je Tag, "
            "wenn der Gegner die Kontrollwahrscheinlichkeiten kennt. Zählt er nur Tage, sind es:\n\n"
            "| beobachtete Tage | " + " | ".join(ev.tausender(n) for n in C.TAGE_KURVE) + " |\n|" + "---|" * (len(C.TAGE_KURVE) + 1) + "\n"
            "| Euro je Tag | " + " | ".join(ev.komma(lehr[str(n)]["wert"]) for n in C.TAGE_KURVE) + " |"
        )

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
st.subheader("🚧 Wo die Annahmen enden")
(w_alle, angesagt), ohne_wert, ohne_bluffs = _alle_anzeigen(bool(folge))
w99, w100 = (AN.regel(np.array(C.GEWINN, dtype=float), C.STRAFE, ev.theta_von(bool(folge)), a).wert for a in (0.99, 1.0))
st.markdown(
    f"""
| Annahme | Was passiert, wenn sie nicht gilt |
|---|---|
| **Nur die Ansage der gewählten Linie, kein Wechsel** | Sieht er vor der Tat die Ansagen **aller** Linien (Anzeigetafel) oder darf er sie nacheinander ansehen und wechseln, verrät das ganze Bild mehr als eine Anzeige, denn ein Team heißt: genau eine Linie ist kontrolliert. {ev.verdict_alle(w_alle, ohne_wert, ohne_bluffs)} An {ev.prozent(angesagt)} der Tage fährt er sogar auf einer angesagten Linie schwarz. (Regel mit 100 % Bluffs, unverändert, Bluffs je Linie unabhängig gezogen; eine Regel für diesen Fall ist hier nicht gesucht.) |
| **Der Betreiber hält sich an die Regel** | An einem einzelnen Tag lohnt es sich, anders anzusagen: Mit Team still zu bleiben, lockt den Gegner in die Strafe. Wie er einen Regelbruch bemerkt, ist nicht modelliert. |
| **Er kennt die Regel** | Wer nur Tage zählt, fährt bei 100 % Bluffs in rund 9 von 10 Beobachtungsfolgen trotz Ansage schwarz (Folgeschaden 0,5): Reiter „Der Gegner zählt nur“. |
| **Bei Gleichstand verzichtet er** | Bei genau 100 % ist er nach der Ansage unentschieden. Mit 99 % Bluffs lohnt die Schwarzfahrt nach einer Ansage für ihn sicher nicht mehr; der Wert ist dann {ev.komma(w99)} statt {ev.komma(w100)} Euro. |
| **Ein Gegner, eine Fahrt je Tag, ein Team** | Linien ohne Fahrplan und Wege, Gewinne dem Betreiber bekannt. Alle Zahlen gelten für dieses erfundene Beispiel. |
| **Fahrkartenkontrolle so modelliert** | Die bekannte Anwendung TRUSTS (Los Angeles) rechnet ein anderes Spiel: viele Fahrgäste, jeder kauft eine Karte oder nicht, Nullsumme. |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind die Gewinne $g_t$ der Linien, die Strafe $s$, der Folgeschaden $\theta$ und ein Team. Gesucht sind die Kontrollwahrscheinlichkeiten $z_t$ und je Linie eine Ansageregel.
Der Betreiber legt sich zuerst fest, der Gegner antwortet (ein Sicherheitsspiel nach Stackelberg).

| Symbol | Bedeutung |
|---|---|
| $z$ | Kontrollwahrscheinlichkeit einer Linie, Summe über alle Linien = 1 |
| $p$ | Anteil der Tage „Team da und Ansage“ |
| $q$ | Anteil der Tage „kein Team und Ansage“ (Bluff) |
| $g$, $s$ | Gewinn des Gegners ohne Kontrolle, Strafe |
| $\theta$ | Folgeschaden je Euro Gewinn |
| $U$ | Wert, den jede kontrollierte Linie für den Gegner hat |

**Die beste Ansageregel einer Linie** (lineares Programm der Arbeit, hier für dieses Spiel eingesetzt; der Betreiber erhält bei Stille $s$ mit Team und $-(1+\theta)\,g$ ohne):

$$\max_{p,q}\ (z-p)\,s - (1-z-q)\,(1+\theta)\,g \quad\text{u. d. N.}\quad -s\,p + g\,q \le 0,\ \ -s\,(z-p) + g\,(1-z-q) \ge 0,\ \ 0\le p\le z,\ \ 0\le q\le 1-z$$

Die erste Bedingung heißt: Nach einer Ansage lohnt die Schwarzfahrt nicht; die zweite: Bei Stille lohnt sie. Im Fahrkartenspiel ist die Lösung $p = z$ und, solange $(g+s)\,z \le g$, die **Höchstmenge**

$$q^* = \frac{z\,s}{g}.$$

**Gewinn.** Still bleibt es an $1-z-q^* = 1 - z\,(g+s)/g$ der Tage, dann ist sicher frei; der Gegnerwert bleibt $U = g - (g+s)\,z$, derselbe wie ohne Ansage. Der Betreiber erhält $-(1+\theta)\,U$ statt $-(1+\theta)\,U - \theta\,s\,z$: Die Ansage bringt $\theta\,s\,z$ der angegriffenen Linie.

**Bluffmenge $\beta$ (in % der Höchstmenge, hier $\beta \le 100\,\%$).** $q = \beta\,z\,s/g$. Linienwert für den Gegner: $(1-z-q)\,g = g - (g+\beta s)\,z$. Die Kontrollen ergeben sich aus der Niveaugleichung
$\sum_t \max\!\left(0, \frac{g_t - U}{g_t + \beta s}\right) = 1$, der Betreiberwert ist $-(1+\theta)\,U$. Ohne Ansage gilt dasselbe mit $\beta = 1$ im Nenner und Wert $-(1+\theta)\,U - \theta\,s\,z$.

**Zählender Gegner.** Je Linie $h$ = Tage „Ansage und Kontrolle“, $b$ = Tage „Ansage ohne Kontrolle“ aus $N$ Tagen. Geschätzter Wert $\frac{(N-h-b)\,g + \max(0,\ g\,b - s\,h)}{N}$, nach einer Ansage Schwarzfahrt, wenn $g\,b > s\,h$.
Gleichstände entscheidet er zugunsten des Betreibers.

**Literatur.** H. Xu, Z. Rabinovich, S. Dughmi, M. Tambe: *Exploring Information Asymmetry in Two-Stage Security Games*, AAAI 2015, S. 1057–1063 (Konferenzfassung). Von dort stammen die Ansageregel und die Voraussetzungen (Bindung an die Regel, Gleichstand zugunsten des Verteidigers, der Gegner sieht vor Ort nicht, ob geschützt).
Dort ist gezeigt: Mit Ansage ist der Verteidiger je Ziel nie schlechter gestellt (Proposition 1), strikt besser nur unter einer Bedingung, die in Nullsummenspielen nie erfüllt ist (Theorem 1), und der Angreifer steht weder besser noch schlechter (Theorem 2).
Die Größe des Gewinns im Beispiel, die Bluffmenge und das Verhalten gegen den zählenden Gegner sind hier selbst gerechnet.
        """
    )

with pdf_bereich:
    zeilen_pdf = [("Bluffs (% der Höchstmenge)", e.bluff), ("Folgeschaden", ev.komma(e.theta, 1)), ("Ohne Ansage (Euro je Tag)", ev.komma(e.ohne)),
                  ("Mit dieser Regel (Euro je Tag)", ev.komma(e.regel.wert)), ("Ein Team mehr, ohne Ansage (Euro je Tag)", ev.komma(e.team))]
    stand = (e.bluff, e.theta)
    if st.button("📄 PDF erstellen", key="pdf_knopf"):
        st.session_state["pdf"] = (bericht("Ansagen, die auch als Bluff abschrecken", zeilen_pdf, list(KOPF_TABELLE), linien_zeilen, [text]), stand)
    if st.session_state.get("pdf", (None, None))[1] == stand:
        st.download_button("📥 PDF herunterladen", st.session_state["pdf"][0], file_name="kontrollansagen.pdf", mime="application/pdf", key="pdf_laden")

sync_query_params({"bluff_slider": int(bluff), "folge_toggle": bool(folge), "tage_wahl": int(tage), "bluff_tab": int(bluff_tab)})

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
