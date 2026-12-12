"""Altair grafikon za `Graf` iz obracun.py: krivulja cijene s označenom trenutnom tačkom."""

from typing import cast

import altair as alt

from obracun import Graf

TINTA = "#14233C"
SIGNAL = "#F5C400"
GRESKA = "#B3261E"
PRIGUSENA = "#55657D"


def napravi_grafikon(graf: Graf) -> alt.LayerChart:
    x = alt.X("x:Q", title=graf.x_naziv)
    y = alt.Y("y:Q", title=graf.y_naziv)
    podaci = [{"x": float(a), "y": float(b)} for a, b in graf.tacke]
    trenutna = [{"x": float(graf.trenutna[0]), "y": float(graf.trenutna[1])}]

    slojevi = [
        alt.Chart(alt.InlineData(values=podaci))
        .mark_line(color=TINTA, strokeWidth=2.5)
        .encode(x=x, y=y, tooltip=[alt.Tooltip("x:Q", title=graf.x_naziv), alt.Tooltip("y:Q", title=graf.y_naziv)]),
        alt.Chart(alt.InlineData(values=trenutna))
        .mark_point(filled=True, size=190, color=SIGNAL, stroke=TINTA, strokeWidth=2.5, opacity=1)
        .encode(x=x, y=y),
    ]
    if graf.referenca is not None:
        vrijednost, naziv = graf.referenca
        referenca = alt.Chart(alt.InlineData(values=[{"y": float(vrijednost), "naziv": naziv}]))
        slojevi.append(referenca.mark_rule(color=GRESKA, strokeDash=[6, 4], strokeWidth=2).encode(y="y:Q"))
        slojevi.append(
            referenca.mark_text(align="left", dx=6, dy=-8, color=GRESKA, fontWeight=600).encode(
                y="y:Q", text="naziv:N", x=alt.value(4)
            )
        )

    grafikon = (
        alt.layer(*slojevi)
        .properties(height=320)
        .configure_axis(gridColor="#C5D0DD", domainColor=TINTA, tickColor=TINTA, labelColor=TINTA, titleColor=PRIGUSENA)
        .configure_view(stroke=None, fill="#FDFDFB")
    )
    return cast(alt.LayerChart, grafikon)
