"""Abbildungen: Lernkurven und die Halle mit den Pfeilen einer Etappe (alle Achsen fest)."""

import plotly.graph_objects as go

import etn_constants as C
import etn_kern as k

_ACHSE = dict(fixedrange=True, showgrid=False, zeroline=False, showticklabels=False)
PFEILE = ("↑", "→", "↓", "←")


def figur_kurven(kurven, t):
    """`kurven`: {"ohne"/"mit": Kennzahlen}; senkrechte Linie bei t."""
    fig = go.Figure()
    for name, kv in kurven.items():
        x = kv["punkte"]
        fig.add_trace(go.Scatter(x=x + x[::-1], y=kv["q75"] + kv["q25"][::-1], fill="toself", fillcolor=C.BAND[name], line=dict(width=0),
                                 hoverinfo="skip", showlegend=False))
    for name, kv in kurven.items():
        fig.add_trace(go.Scatter(x=kv["punkte"], y=kv["median"], mode="lines+markers", name=C.LINIEN_NAMEN[name],
                                 line=dict(color=C.FARBEN[name], width=3 if name == "mit" else 2.2), marker=dict(size=4),
                                 hovertemplate="%{x} Schritte: %{y:.0%}<extra>" + C.LINIEN_NAMEN[name] + "</extra>"))
    fig.add_vline(x=t, line=dict(color="rgba(128,128,128,0.8)", width=1.5, dash="dash"))
    fig.add_hline(y=1.0, line=dict(color="rgba(128,128,128,0.5)", width=1, dash="dot"))
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      xaxis=dict(type="log", title="Schritte in der Halle", fixedrange=True, tickvals=[500, 2000, 5000, 20000, 100000],
                                 ticktext=["500", "2 000", "5 000", "20 000", "100 000"]),
                      yaxis=dict(title="Anteil am Bestmöglichen", range=[-0.03, 1.07], tickformat=".0%", fixedrange=True))
    return fig


def etappen_zuege(tor):
    """{Zelle: Zugnummer} der Etappe zum Tor Nummer `tor` (von überall)."""
    w = k.Welt()
    H = k.teilziel_optionen(w, [w.s(k.TUEREN[tor])])
    return {w.zellen[s]: int(H.pol[0, s]) for s in range(w.S) if H.pol[0, s] >= 0}


def figur_halle(tor, ziel, hoehe=420):
    w = k.Welt()
    fig = go.Figure()
    zeilen, spalten = len(k.LAYOUT), len(k.LAYOUT[0])
    formen = []
    for r in range(zeilen):
        for c in range(spalten):
            if k.LAYOUT[r][c] == "w":
                farbe = "rgba(90,90,90,0.75)"
            elif (r, c) == k.TUEREN[tor]:
                farbe = "rgba(47,107,101,0.75)"
            elif (r, c) in k.TUEREN:
                farbe = "rgba(214,160,40,0.55)"
            else:
                farbe = "rgba(150,150,150,0.10)"
            formen.append(dict(type="rect", x0=c - 0.5, x1=c + 0.5, y0=r - 0.5, y1=r + 0.5, fillcolor=farbe, line=dict(width=0.5, color="rgba(128,128,128,0.35)"), layer="below"))
    fig.update_layout(shapes=formen)
    zuege = etappen_zuege(tor)
    pfeile = {z: PFEILE[a] for z, a in zuege.items() if z not in (k.START, ziel)}
    fig.add_trace(go.Scatter(x=[c for r, c in pfeile], y=[r for r, c in pfeile], mode="text", text=list(pfeile.values()), textfont=dict(size=15),
                             hoverinfo="skip", showlegend=False))
    for zelle, text in ((k.START, "S"), (ziel, "Z")):
        fig.add_annotation(x=zelle[1], y=zelle[0], text=f"<b>{text}</b>", showarrow=False, font=dict(size=15, color="#1f2937"), bgcolor="rgba(255,255,255,0.92)")
    fig.add_trace(go.Scatter(x=[c for r, c in w.zellen], y=[r for r, c in w.zellen], mode="markers", marker=dict(size=14, opacity=0),
                             hovertemplate="Zeile %{y}, Spalte %{x}<extra></extra>", showlegend=False))
    fig.add_trace(go.Scatter(x=[-0.6, spalten - 0.4], y=[-0.6, zeilen - 0.4], mode="markers", marker=dict(size=1, opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_layout(height=hoehe, margin=dict(l=4, r=4, t=4, b=4), plot_bgcolor="rgba(0,0,0,0)",
                      xaxis=dict(**_ACHSE), yaxis=dict(autorange="reversed", scaleanchor="x", **_ACHSE))
    return fig
