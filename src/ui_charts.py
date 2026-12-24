"""Componentes visuais e mapas com fundo vetorial local."""

import plotly.graph_objects as go
import streamlit as st

from src.ui_data import numero

PETROLEO = "#075B68"
VERDE = "#168F8B"
LARANJA = "#C35827"
CINZA = "#566F79"
ESCALA = ["#E4F3F0", "#A3DBD2", "#50B6AE", "#188382", "#075B68", "#103345"]
CALOR = ["#FDEEDB", "#FAB972", "#EA7941", "#BB4025", "#811F31"]


def titulo(nome, escopo):
    st.html('<div class="prf-label">PRF &nbsp; / &nbsp; Sinistros em rodovias federais</div>')
    st.title(nome)
    st.caption(escopo)


def cards(valores):
    for coluna, (nome, valor) in zip(st.columns(len(valores), gap="small"), valores):
        coluna.metric(nome, valor, border=True, width="stretch")


def grafico(fig, altura=330, *, mapa=False):
    fig.update_layout(
        height=altura, template="plotly_white", separators=",.", paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=5, r=12, t=25, b=10),
        font=dict(family="Arial, sans-serif", size=12, color="#334E59"),
        hoverlabel=dict(bgcolor="#173844", font_color="white", align="left"),
    )
    if mapa:
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), coloraxis_colorbar=dict(
            orientation="h", x=.5, y=0, yanchor="top", len=.8, thickness=9, title=None,
            tickformat=",.2f" if fig.layout.coloraxis.colorbar.tickformat == ",.2f" else ",.0f",
        ))
    else:
        fig.update_xaxes(automargin=True, gridcolor="#E8EFF0", zeroline=False)
        fig.update_yaxes(automargin=True, gridcolor="#E8EFF0", zeroline=False)
    st.plotly_chart(fig, width="stretch", theme=None,
                    config={"displayModeBar": False, "scrollZoom": False, "displaylogo": False})


def mapa_local(fig, geo, casas=0):
    # O preset carto-positron depende de tiles remotos. Antes da serialização,
    # substituímos a fonte de fundo pelo GeoJSON local com paleta clara equivalente.
    estilo = {
        "version": 8, "name": "carto-positron",
        "sources": {"ufs": {"type": "geojson", "data": geo}},
        "layers": [
            {"id": "fundo", "type": "background", "paint": {"background-color": "#EDF4F6"}},
            {"id": "territorio", "type": "fill", "source": "ufs", "paint": {"fill-color": "#FCFCF9"}},
            {"id": "limites", "type": "line", "source": "ufs",
             "paint": {"line-color": "#A9BBC0", "line-width": 0.85}},
        ],
    }
    fig.update_layout(map_style=estilo, coloraxis_colorbar_tickformat=f",.{casas}f")
    return fig


def barras(df, rotulo, metrica, legenda, casas=0, cor=PETROLEO):
    dados = df.sort_values(metrica)
    textos = [numero(v, casas) for v in dados[metrica]]
    fig = go.Figure(go.Bar(
        x=dados[metrica], y=dados[rotulo], orientation="h", text=textos,
        marker_color=cor, textposition="outside", cliponaxis=False,
        customdata=dados[["ocorrencias", "mortos"]],
        hovertemplate=("<b>%{y}</b><br>" + legenda + " · %{text}<br>"
                       "Sinistros · %{customdata[0]:,.0f}<br>Mortos · %{customdata[1]:,.0f}<extra></extra>"),
    ))
    fig.update_layout(bargap=.35)
    fig.update_yaxes(type="category", showgrid=False)
    fig.update_xaxes(visible=False, range=[0, max(1, dados[metrica].max() * 1.35)])
    return fig
