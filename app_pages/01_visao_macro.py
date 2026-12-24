"""Evolução nacional e distribuição geográfica."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.ui_charts import ESCALA, LARANJA, PETROLEO, barras, cards, grafico, mapa_local, titulo
from src.ui_data import (FEATURE_ID, METRICAS, NOMES, agrupar, camera_ufs, comparativo,
                         malha, numero, percentual, serie_macro, taxa, variacao)

s = st.session_state
serie, estados = serie_macro()
inicio, fim = s.anos
escopo = ", ".join(s.ufs or s.regioes) or "Brasil"
periodo = str(inicio) if inicio == fim else f"{inicio}–{fim}"
if s.parcial:
    periodo += " e jan–nov de 2026"
titulo("Visão Macro & Brasil", f"{escopo}  ·  {periodo}  ·  {', '.join(s.pistas) or 'Todas as pistas'}")
if serie.empty:
    st.info("Sem registros nessa seleção. Amplie o período ou retire um filtro.")
    st.stop()

fechados = serie[serie.eh_ano_completo].set_index("ano")
totais = serie[["ocorrencias", "feridos_graves", "mortos", "com_vitima"]].sum()
yoy = None
if fim in fechados.index and fim - 1 in fechados.index:
    yoy = variacao(fechados.at[fim, "ocorrencias"], fechados.at[fim-1, "ocorrencias"])
cards([
    ("Sinistros", numero(totais.ocorrencias)),
    ("Feridos graves", numero(totais.feridos_graves)),
    ("Mortos", numero(totais.mortos)),
    ("Mortos/100 sinistros", numero(taxa(totais.mortos, totais.ocorrencias), 2)),
    ("Mortos/100 com vítima", numero(taxa(totais.mortos, totais.com_vitima), 2)),
    (f"Sinistros · YoY {fim}", percentual(yoy)),
])
if yoy is None:
    st.caption("A variação anual requer dois anos fechados consecutivos no recorte.")
if (s.ufs or s.regioes or s.pistas) and any(inicio <= ano <= fim for ano in (2007, 2008, 2012)):
    st.caption("A série nacional preserva 12 registros sem UF em 2007, 2008 e 2012. "
               "Os recortes por região, UF ou pista usam a base estadual, que exclui esses registros.")

linha, ytd = st.columns([1.7, 1], gap="medium")
with linha, st.container(border=True):
    st.subheader("Como evoluíram os sinistros?")
    modo = st.segmented_control("Série", ["Todos os sinistros", "Apenas com vítimas"],
                                default="Todos os sinistros", required=True, label_visibility="collapsed")
    campo = "ocorrencias" if modo == "Todos os sinistros" else "com_vitima"
    fig = go.Figure(go.Scatter(
        x=fechados.index, y=fechados[campo], mode="lines+markers", line=dict(color=PETROLEO, width=3),
        marker_size=7, fill="tozeroy", fillcolor="rgba(22,143,139,.085)",
        hovertemplate="<b>%{x}</b><br>" + modo + " · %{y:,.0f}<extra></extra>",
    ))
    if s.parcial:
        parte = serie.loc[~serie.eh_ano_completo, ["ano", campo]]
        if fim + 1 in parte.ano.values and fim in fechados.index:
            fig.add_scatter(x=[fim, fim+1], y=[fechados.at[fim, campo], parte[campo].iloc[0]],
                            mode="lines", line=dict(dash="dot", color=LARANJA), hoverinfo="skip")
        fig.add_scatter(x=parte.ano, y=parte[campo], marker=dict(color=LARANJA, size=11),
                        mode="markers", hovertemplate="<b>%{x} · jan–nov</b><br>" + modo + " · %{y:,.0f}<extra></extra>")
    for ano, marco in [(2015, "e-DAT"), (2017, "BAT")]:
        if inicio <= ano <= fim:
            fig.add_vline(x=ano, line_dash="dot", line_color="#8CA3A6",
                          annotation_text=f"{marco} {ano}", annotation_font_size=11,
                          annotation_position="top left" if ano == 2015 else "top right")
    fig.update_layout(showlegend=False)
    fig.update_xaxes(tickformat="d", dtick=2 if serie.ano.max()-inicio > 12 else 1, showgrid=False)
    fig.update_yaxes(tickformat=",.0f", rangemode="tozero")
    grafico(fig, 270)
    st.caption("2015 · e-DAT mudou a cobertura de sinistros sem vítimas. 2017 · início do BAT."
               + (" O ponto laranja representa 11 meses." if s.parcial else ""))

with ytd, st.container(border=True):
    st.subheader("Comparativo YTD · jan–nov 2025 × 2026")
    st.caption("Mesmos 11 meses de cada ano, independentemente do período lateral.")
    dados = comparativo()
    linhas = []
    for nome, coluna in [("Sinistros", "ocorrencias"), ("Com vítima", "com_vitima"), ("Mortos", "mortos")]:
        a, b = dados[coluna]
        delta = variacao(b, a)
        linhas.append(f"<tr><td>{nome}</td><td>{numero(a)}</td><td>{numero(b)}</td>"
                      f"<td><b>{percentual(delta)}</b></td></tr>")
    st.html('<table class="prf-compare"><thead><tr><th>Indicador</th><th>2025</th><th>2026</th>'
            '<th>Variação</th></tr></thead><tbody>' + "".join(linhas) + "</tbody></table>")
    st.caption("O comparativo segue os filtros de região e UF. " +
               ("O filtro de pista não se aplica à série mensal." if s.pistas else "Inclui todos os tipos de pista."))

st.subheader("Onde se concentram os sinistros e as mortes?")
a, b = st.columns([2, 1])
escolha = a.selectbox("Métrica geográfica", list(METRICAS))
grupo = b.segmented_control("Comparar por", ["Região", "UF"], default="Região", required=True)
metrica = METRICAS[escolha]
casas = 0 if metrica in ("ocorrencias", "mortos") else 2
ufs = agrupar(estados, ["uf", "cod_ibge", "regiao"])
ufs["nome"] = ufs.uf.map(NOMES)
geo, limites = malha()
centro, zoom = camera_ufs(ufs.cod_ibge, limites)
mapa, ranking = st.columns([1.1, 1])
with mapa, st.container(border=True):
    st.subheader(f"{escolha} por UF")
    fig = px.choropleth_map(
        ufs, geojson=geo, featureidkey=FEATURE_ID, locations="cod_ibge", color=metrica,
        center=centro, zoom=zoom, map_style="carto-positron", color_continuous_scale=ESCALA,
        custom_data=["nome", "uf", "regiao", "ocorrencias", "mortos", "letalidade", "mortos_por_100_com_vitima"],
    )
    fig.update_traces(marker_line_color="white", marker_line_width=1, hovertemplate=(
        "<b>%{customdata[0]} · %{customdata[1]}</b> · %{customdata[2]}<br>"
        "Sinistros · %{customdata[3]:,.0f}<br>Mortos · %{customdata[4]:,.0f}<br>"
        "Mortos/100 sinistros · %{customdata[5]:,.2f}<br>Mortos/100 com vítima · %{customdata[6]:,.2f}<extra></extra>"
    ))
    grafico(mapa_local(fig, geo, casas), 460, mapa=True)
with ranking, st.container(border=True):
    eixo = "uf" if grupo == "UF" else "regiao"
    comparacao = agrupar(estados, eixo)
    st.subheader(f"{escolha} por {grupo.lower() if grupo != 'UF' else 'UF'}")
    with st.container(height=460, border=False):
        grafico(barras(comparacao, eixo, metrica, escolha, casas), max(265, len(comparacao)*29))
st.caption("Taxas calculadas sobre os totais da seleção. O denominador é o número de sinistros registrados "
           "ou de sinistros com vítima. A base não mede exposição ao tráfego.")
