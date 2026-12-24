"""Análise de trechos homogêneos em distância no BAT."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.ui_charts import CALOR, CINZA, LARANJA, cards, grafico, mapa_local, titulo
from src.ui_data import camera, filtrar, malha, numero, ranquear, tabela

METRICAS = {"Volume": "ocorrencias", "Mortos/100": "letalidade", "Severidade/100": "severidade",
            "Índice Ponderado/100": "indice_ponderado_100"}
titulo("Hotspots BR/km", "BAT · 2017–2025 · Anos completos agrupados. O período lateral e o ano parcial "
       "não alteram esta página. O filtro de pista seleciona o tipo predominante no trecho e inclui "
       "sinistros de outros tipos de pista nesse mesmo trecho.")

with st.container(border=True):
    a, b, c, d = st.columns([1, 1.25, 1.2, 1.4])
    km = a.segmented_control("Extensão", [10, 20], format_func=lambda x: f"{x} km", default=10,
                             required=True, key="largura_km")
    modo = b.selectbox("Ranking", ["Top N Brasil", "Top N por UF"])
    por_uf = modo == "Top N por UF"
    todos = tabela(f"hotspots_{km}km")
    base = filtrar(todos, pista="tipo_pista_predominante")
    brs = sorted(base.br.unique(), key=int)
    rodovia = c.selectbox("Rodovia", brs, index=None, placeholder="Todas as BRs",
                          format_func=lambda br: "BR-" + br.zfill(3) if br else "Todas as BRs")
    escolha = d.selectbox("Ordenar por", list(METRICAS), index=3)
    metrica = METRICAS[escolha]
    a, b = st.columns(2)
    corte = a.slider("Mínimo de sinistros por trecho", min_value=int(todos.ocorrencias.min()),
                     max_value=300, value=20 if km == 10 else 30, key=f"corte_{km}")
    limite = b.slider("Limite de trechos no mapa", 1, 1000, 200, key="limite_mapa")
    if por_uf:
        por_estado = st.number_input("Trechos por UF", min_value=1, max_value=1000, value=5, step=1)
    st.caption("Severidade soma mortos e feridos graves por 100 sinistros. O índice atribui 13 pontos "
               "por morte, 5 por ferido grave e 1 por ferido leve, por 100 sinistros.")

if rodovia:
    base = base[base.br == rodovia]
dados = ranquear(base, metrica, corte, por_uf)
if dados.empty:
    st.info("Nenhum trecho atende à seleção. Reduza o corte ou amplie os filtros de pista, UF ou BR.")
    st.stop()

dados["rodovia"] = "BR-" + dados.br.str.zfill(3)
dados["trecho"] = (dados.rodovia + " · " + dados.uf + " · km " + dados.faixa_km.astype(int).astype(str)
                   + "–" + (dados.faixa_km + km).astype(int).astype(str))
selecionados = dados.groupby("uf").head(por_estado) if por_uf else dados
pontos = selecionados.dropna(subset=["lat_mediana", "lon_mediana"]).head(limite)
lider = dados.iloc[0]
cards([("Trechos elegíveis", numero(len(dados))), ("Sinistros nos trechos", numero(dados.ocorrencias.sum())),
       ("Mortos", numero(dados.mortos.sum())), ("Trechos no mapa", numero(len(pontos)))])
st.subheader(f"Maior valor de {escolha.lower()} · {lider.trecho}")
st.caption(f"{escolha} · {numero(lider[metrica], 0 if metrica == 'ocorrencias' else 2)}   /   "
           f"{numero(lider.ocorrencias)} sinistros   /   {numero(lider.mortos)} mortos   /   "
           f"{numero(lider.feridos_graves)} feridos graves")
if lider.ocorrencias <= 1.25 * corte:
    st.info(f"O líder tem {numero(lider.ocorrencias)} sinistros, perto do corte de {corte}. "
            "Um evento extremo pode concentrar grande parte dos óbitos. Aumente o mínimo "
            "para testar a estabilidade da posição.", icon=":material/info:")
else:
    st.caption("Trechos com poucas ocorrências têm taxas mais instáveis. Teste cortes maiores para avaliar a posição.")

CAMPOS = ["trecho", "tipo_pista_predominante", "ocorrencias", "mortos", "feridos_graves",
          "letalidade", "severidade", "indice_ponderado_100", "posicao", "posicao_uf",
          "rank_brasil", "rank_uf", "ocorrencias_com_coord"]
HOVER = (
    "<b>%{customdata[0]}</b><br>Pista predominante · %{customdata[1]}<br>"
    "Sinistros · %{customdata[2]:,.0f}  |  Com coordenada · %{customdata[12]:,.0f}<br>"
    "Mortos · %{customdata[3]:,.0f}  |  Feridos graves · %{customdata[4]:,.0f}<br>"
    "Mortos/100 · %{customdata[5]:,.2f}<br>Severidade/100 · %{customdata[6]:,.2f}<br>"
    "Índice/100 · %{customdata[7]:,.2f}<br>Posição na seleção · %{customdata[8]}  |  UF · %{customdata[9]}<br>"
    "Índice original · Brasil %{customdata[10]}  |  UF %{customdata[11]}<extra></extra>"
)


def para_hover(df):
    return df[CAMPOS].assign(**{c: df[c].astype("Int64").astype("string").fillna("—")
                                for c in ("rank_brasil", "rank_uf")})


esquerda, direita = st.columns(2)
with esquerda, st.container(border=True):
    st.subheader("Onde estão os trechos prioritários?")
    if pontos.empty:
        st.info("Não há coordenadas válidas para exibir neste recorte.")
    else:
        geo, _ = malha()
        centro, zoom = camera(pontos.lon_mediana, pontos.lat_mediana)
        fig = px.scatter_map(
            pontos, lat="lat_mediana", lon="lon_mediana", size="ocorrencias", size_max=31,
            opacity=.8, color=metrica, color_continuous_scale=CALOR, center=centro, zoom=zoom,
            map_style="carto-positron",
        )
        fig.update_traces(customdata=para_hover(pontos).to_numpy(), hovertemplate=HOVER, marker_sizemin=4)
        grafico(mapa_local(fig, geo, 0 if metrica == "ocorrencias" else 2), 450, mapa=True)
    st.caption(f"Tamanho · sinistros. Cor · {escolha.lower()}. Os pontos usam as medianas das coordenadas "
               "válidas. " + ("O limite do mapa distribui as primeiras posições entre as UFs." if por_uf else ""))
with direita, st.container(border=True):
    st.subheader("Frequência × severidade")
    x, y = dados.ocorrencias.median(), dados.severidade.median()
    fig = go.Figure(go.Scattergl(
        x=dados.ocorrencias, y=dados.severidade, mode="markers",
        marker=dict(size=7, opacity=.65, color=dados.letalidade, colorscale=CALOR, showscale=True,
                    colorbar=dict(orientation="h", thickness=8, len=.7, title="Mortos/100")),
        customdata=para_hover(dados).to_numpy(), hovertemplate=HOVER,
    ))
    fig.add_vline(x=x, line_dash="dot", line_color=CINZA)
    fig.add_hline(y=y, line_dash="dot", line_color=CINZA)
    fig.add_annotation(text="Acima das duas medianas", x=.99, y=1.07, xref="paper", yref="paper",
                       xanchor="right", showarrow=False, font_color=LARANJA)
    fig.update_xaxes(type="log", title="Sinistros · escala logarítmica", tickformat=",.0f")
    fig.update_yaxes(title="Mortos e feridos graves / 100", rangemode="tozero")
    grafico(fig, 450)
    st.caption(f"Todos os elegíveis. Medianas de {numero(x, 1)} sinistros e {numero(y, 2)} vítimas "
               "mortas ou gravemente feridas por 100 sinistros. O quadrante superior direito supera ambas.")

st.subheader("Classificação dos trechos")
st.caption(f"Posições recalculadas por {escolha.lower()} na seleção, com empates. O limite do mapa não reduz "
           "o CSV. Os ranks originais no mapa e no arquivo usam o índice com cortes de 20 e 30 sinistros. "
           "Sem volume de tráfego, a posição não mede o risco por veículo.")
colunas = {"posicao": "Posição", "posicao_uf": "Posição UF", "trecho": "Trecho",
           "tipo_pista_predominante": "Pista predominante", "ocorrencias": "Sinistros",
           "mortos": "Mortos", "feridos_graves": "Graves", "letalidade": "Mortos/100",
           "severidade": "Severidade/100", "indice_ponderado_100": "Índice/100"}
exibir = selecionados.sort_values(["uf", "posicao_uf"]) if por_uf else selecionados
st.dataframe(exibir[list(colunas)], column_config=colunas, hide_index=True, width="stretch", height=385)
st.download_button("Baixar classificação em CSV", exibir.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                   file_name=f"trechos_prf_{km}km.csv", mime="text/csv", icon=":material/download:",
                   width="content", on_click="ignore")
