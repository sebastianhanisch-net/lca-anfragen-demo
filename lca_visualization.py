"""Plotly-Figuren der Demo (alle Achsen fest, `fixedrange`): Baum (Tiefe senkrecht), Gesamtkosten gegen Anfragezahl, Abstand, Vorberechnung je Knoten, Wanduhr, Bereichsminimum."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

import lca_baeume as B
import lca_constants as C

Q_GITTER = tuple(int(round(10 ** (k / 4))) for k in range(0, 25))   # 1 .. 10^6 in Viertel-Zehnerpotenzen


def _fest(fig, hoehe=380):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def baum_koordinaten(par):
    """(x, y) je Knoten: y = −Tiefe, x = Blattreihenfolge (Eltern in der Mitte ihrer Kinder). Iterativ."""
    n = len(par)
    ch = B.kinder(par)
    tiefe = B.tiefen(par)
    x = [0.0] * n
    naechste = 0
    stapel = [(0, False)]
    while stapel:
        u, fertig = stapel.pop()
        if not ch[u]:
            x[u] = float(naechste)
            naechste += 1
        elif fertig:
            x[u] = (x[ch[u][0]] + x[ch[u][-1]]) / 2
        else:
            stapel.append((u, True))
            for c in reversed(ch[u]):
                stapel.append((c, False))
    return x, [-t for t in tiefe]


def build_baum(par, hover, markiert=None, beschriftung=None):
    """Baum mit Wurzel oben. `markiert`: {Knoten: (Farbe, Beschriftungsfarbe)} für die hervorgehobenen Knoten (u, v, LCA); alle anderen grau."""
    n = len(par)
    x, y = baum_koordinaten(par)
    markiert = markiert or {}
    ex, ey = [], []
    for i in range(1, n):
        ex += [x[par[i]], x[i], None]
        ey += [y[par[i]], y[i], None]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(color=C.COLOR_GRAU, width=1.5), hoverinfo="skip", showlegend=False))
    text = beschriftung if beschriftung is not None else [str(i) for i in range(n)]
    gross = n <= 25
    farben = [markiert[i][0] if i in markiert else C.COLOR_ANDERE for i in range(n)]
    fig.add_trace(go.Scatter(x=x, y=y, mode="markers", marker=dict(size=34 if gross else 14, color=farben, line=dict(color="rgba(80,80,80,0.9)", width=1)),
                             hovertext=hover, hoverinfo="text", showlegend=False, selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))
    if gross:
        for i in range(n):
            fig.add_annotation(x=x[i], y=y[i], text=text[i], showarrow=False, font=dict(size=11, color=markiert[i][1] if i in markiert else "black"))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _fest(fig, hoehe=max(260, 80 * (1 + max(B.tiefen(par))) + 40))


def build_gesamtkosten(a, q_marke):
    """Gesamtkosten (Vorberechnung + Q · Mittel je Anfrage) gegen Q, beide Achsen logarithmisch: Median über die Bäume, Band Minimum bis Maximum; senkrechte Linie bei Q der Seitenleiste."""
    fig = go.Figure()
    zw = a["settings"].zaehlweise
    for v in C.VERFAHREN:
        zeilen = np.array([[b["pre"][zw][v] + q * b["mean"][v] for q in Q_GITTER] for b in a["baeume"]], dtype=np.float64)
        med = np.median(zeilen, axis=0)
        if len(a["baeume"]) > 1:
            fig.add_trace(go.Scatter(x=list(Q_GITTER) + list(Q_GITTER)[::-1], y=list(zeilen.max(axis=0)) + list(zeilen.min(axis=0))[::-1], fill="toself", fillcolor=C.VERFAHREN_FARBE[v],
                                     opacity=0.15, line=dict(width=0), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(x=list(Q_GITTER), y=list(med), mode="lines", name=C.VERFAHREN_NAME[v], line=dict(color=C.VERFAHREN_FARBE[v], width=2.5),
                                 hovertemplate="Q = %{x:,.0f}<br>%{y:,.0f} Zugriffe<extra>" + C.VERFAHREN_KURZ[v] + "</extra>"))
    fig.add_vline(x=q_marke, line=dict(color="black", dash="dot", width=1))
    fig.update_xaxes(type="log", title="Anzahl der Anfragen Q")
    fig.update_yaxes(type="log", title=f"Gesamtkosten in Zugriffen ({zw})")
    return _fest(fig, hoehe=420)


def build_abstand(zeilen):
    """Zugriffe je Anfrage gegen den Abstand d (ein Baum, Wege ohne Umkehr); Abstände ohne genug Wege fehlen."""
    fig = go.Figure()
    gemessen = [z for z in zeilen if z["naiv"] is not None]
    for v in C.VERFAHREN:
        fig.add_trace(go.Scatter(x=[z["d"] for z in gemessen], y=[z[v] for z in gemessen], mode="lines+markers", name=C.VERFAHREN_NAME[v], line=dict(color=C.VERFAHREN_FARBE[v]),
                                 hovertemplate="Abstand %{x}<br>%{y:.2f} Zugriffe<extra>" + C.VERFAHREN_KURZ[v] + "</extra>"))
    fig.update_xaxes(title="Abstand d zwischen u und v (Kanten)")
    fig.update_yaxes(title="Zugriffe je Anfrage (Mittel)")
    return _fest(fig)


def build_je_knoten(zeilen):
    """Gezählte Vorberechnung der Euler-Tour + Sparse Table je Knoten (alle Zugriffe) gegen n (logarithmische x-Achse)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[z["n"] for z in zeilen], y=[z["je_knoten"] for z in zeilen], mode="lines+markers", line=dict(color=C.COLOR_EULER),
                             hovertemplate="n = %{x:,.0f}<br>%{y:.1f} Zugriffe je Knoten<extra></extra>", showlegend=False))
    fig.update_xaxes(type="log", title="Knoten n")
    fig.update_yaxes(title="Vorberechnung Euler + Sparse Table, Zugriffe je Knoten", rangemode="tozero")
    return _fest(fig, hoehe=320)


def build_zeit(zeilen):
    """Anfrage in Mikrosekunden (Median, Minimum bis Maximum als Fehlerbalken) je Verfahren und n für eine Baumform (eingefroren)."""
    fig = go.Figure()
    ns = [z["n"] for z in zeilen]
    for v in C.VERFAHREN:
        med = [z[v]["q_us"][1] for z in zeilen]
        fig.add_trace(go.Bar(name=C.VERFAHREN_NAME[v], x=[f"n = {n:,}".replace(",", ".") for n in ns], y=med, marker_color=C.VERFAHREN_FARBE[v],
                             error_y=dict(type="data", symmetric=False, array=[z[v]["q_us"][2] - z[v]["q_us"][1] for z in zeilen], arrayminus=[z[v]["q_us"][1] - z[v]["q_us"][0] for z in zeilen])))
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Mikrosekunden je Anfrage (Median, Balken: Minimum bis Maximum)", type="log")
    return _fest(fig)


def build_feld(a, i, j, minimum):
    """Balkendiagramm des Feldes; der Bereich i..j ist eingefärbt, das Minimum des Bereichs hervorgehoben."""
    n = len(a)
    farben = [C.COLOR_ANDERE] * n
    for t in range(i, j + 1):
        farben[t] = C.COLOR_LIFTING
    farben[minimum] = C.COLOR_EULER
    fig = go.Figure(go.Bar(x=list(range(n)), y=list(a), marker_color=farben, hovertemplate="Position %{x}<br>Wert %{y}<extra></extra>"))
    fig.update_xaxes(title="Position", dtick=1)
    fig.update_yaxes(title="Wert")
    return _fest(fig, hoehe=280)
