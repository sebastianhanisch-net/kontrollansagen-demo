"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange); keine Legende, die Linien sind direkt beschriftet."""

import plotly.graph_objects as go

import kan_constants as C
from kan_evaluation import komma, tausender


def _rahmen(fig, hoehe):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=30, b=10), showlegend=False, plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(fixedrange=True, zeroline=False)
    fig.update_yaxes(fixedrange=True, zeroline=False)
    return fig


def build_bluffkurve(punkte, ohne, bluff, wert, hoehe=390):
    """Betreiberwert über der Bluffmenge: bis 100 % die neu geplante Regel, darüber der Wert ohne Ansage (die Stufe).

    punkte: (Bluffs in Prozent, Wert) von 0 bis 100; ohne: Wert ohne Ansage; bluff, wert: Marke am Reglerwert."""
    fig = go.Figure()
    fig.add_hline(y=ohne, line=dict(color=C.COLOR_OHNE, width=2, dash="dash"))
    fig.add_vline(x=100, line=dict(color=C.COLOR_GRAU, width=1, dash="dot"))
    fig.add_trace(go.Scatter(x=[p[0] for p in punkte], y=[p[1] for p in punkte], mode="lines", line=dict(color=C.COLOR_REGEL, width=3),
                             hovertemplate="%{x:.0f} % Bluffs: %{y:.2f} Euro<extra></extra>"))
    ende = punkte[-1]
    fig.add_trace(go.Scatter(x=[ende[0], ende[0]], y=[ende[1], ohne], mode="lines", line=dict(color=C.COLOR_NICHT_GEGLAUBT, width=2, dash="dot"), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[100, C.BLUFF_MAX], y=[ohne, ohne], mode="lines", line=dict(color=C.COLOR_NICHT_GEGLAUBT, width=3),
                             hovertemplate="über 100 %: wie ohne Ansage, %{y:.2f} Euro<extra></extra>"))
    fig.add_trace(go.Scatter(x=[100], y=[ende[1]], mode="markers", marker=dict(size=9, color=C.COLOR_REGEL), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[bluff], y=[wert], mode="markers", marker=dict(size=15, color="rgba(0,0,0,0)", line=dict(width=3, color="#4c78a8")),
                             hovertemplate="Ihre Regel: %{y:.2f} Euro<extra></extra>"))
    fig.add_annotation(x=0, y=ohne, text=f"ohne Ansage {komma(ohne)}", showarrow=False, xanchor="left", yanchor="bottom", font=dict(color=C.COLOR_OHNE))
    fig.add_annotation(x=(100 + C.BLUFF_MAX) / 2, y=ohne, text="nicht geglaubt", showarrow=False, yanchor="top", font=dict(color=C.COLOR_NICHT_GEGLAUBT))
    fig.update_xaxes(title_text="Bluffs (in % der Höchstmenge)", range=[-3, C.BLUFF_MAX + 3], dtick=25)
    unten, oben = min(p[1] for p in punkte), max(max(p[1] for p in punkte), ohne)
    rand = max(0.12 * (oben - unten), 0.15)
    fig.update_yaxes(title_text="Betreiberwert (Euro je Tag)", range=[unten - rand, oben + rand])
    return _rahmen(fig, hoehe)


def build_tagekurve(tage, werte, vorsichtig, wahl_tage, bereich, hoehe=370):
    """Wert der gewählten Regel über der Zahl beobachteter Tage, dazu der vorsichtige Plan ohne Ansage. bereich: feste y-Grenzen."""
    fig = go.Figure()
    fig.add_hline(y=vorsichtig, line=dict(color=C.COLOR_OHNE, width=2, dash="dash"))
    fig.add_trace(go.Scatter(x=list(tage), y=list(werte), mode="lines+markers", line=dict(color=C.COLOR_REGEL, width=3), marker=dict(size=7),
                             hovertemplate="%{x} Tage: %{y:.2f} Euro<extra></extra>"))
    i = list(tage).index(wahl_tage)
    fig.add_trace(go.Scatter(x=[wahl_tage], y=[werte[i]], mode="markers", marker=dict(size=16, color="rgba(0,0,0,0)", line=dict(width=3, color="#4c78a8")),
                             hovertemplate="%{x} Tage: %{y:.2f} Euro<extra></extra>"))
    fig.add_annotation(x=0, xref="paper", y=vorsichtig, text=f"vorsichtiger Plan ohne Ansage {komma(vorsichtig)}", showarrow=False,
                       xanchor="left", yanchor="bottom", font=dict(color=C.COLOR_OHNE))
    fig.update_xaxes(title_text="beobachtete Tage", type="log", tickvals=list(tage), ticktext=[tausender(t) for t in tage])
    fig.update_yaxes(title_text="Betreiberwert (Euro je Tag)", range=list(bereich))
    return _rahmen(fig, hoehe)
