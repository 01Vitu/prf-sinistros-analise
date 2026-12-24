"""Reconciliação, cobertura e limites metodológicos."""

import plotly.graph_objects as go
import streamlit as st

from src.ui_charts import ESCALA, cards, grafico, titulo
from src.ui_data import numero, percentual, resumo, tabela

qualidade = resumo("quality_summary")
metricas = resumo("metrics_summary")
saneamento = tabela("annual_sanity")
t = qualidade["totais"]
chaves = metricas["chaves_repetidas"]
nulos = metricas["nulos_uf_br_km"]
hot = metricas["hotspots"]
pre = sum(r["chaves"] for r in chaves["por_ano"] if r["ano"] < 2017)
titulo("Qualidade & Metodologia", "Auditoria nacional · 2007–2026 · Inclui o período parcial até 30/11/2026. "
       "Os indicadores de qualidade consideram a base inteira, independentemente dos filtros da barra lateral.")
cards([("Registros gravados", numero(t["gravadas"])), ("Cobertura por ano", f"{saneamento.ufs.min()}/27 UFs"),
       ("Duplicatas integrais", numero(t["duplicatas_exatas"])), ("Chaves repetidas", numero(chaves["chaves"]))])

with st.container(border=True):
    st.subheader("Os quatro totais de 2025 coincidem com o Anuário da PRF")
    st.caption("Conferência com o Anuário Estatístico PRF 2025, página 13. A diferença é o observado menos "
               "o oficial, dividido pelo oficial. Os valores originais foram mantidos.")
    indicadores = {"sinistros": "Sinistros", "feridos_leves": "Feridos leves",
                   "feridos_graves": "Feridos graves", "mortos": "Mortos"}
    linhas = []
    for ano in (2025, 2024):
        referencia = saneamento.loc[saneamento.ano == ano].iloc[0]
        for campo, nome in indicadores.items():
            dif = referencia[f"{campo}_dif"]
            linhas.append({"Ano": str(ano), "Indicador": nome, "Base da PRF": numero(referencia[campo]),
                           "Anuário": numero(referencia[f"{campo}_oficial"]),
                           "Diferença": numero(dif, sinal=True),
                           "Variação": percentual(referencia[f"{campo}_dif_pct"], 2)})
    st.dataframe(linhas, hide_index=True, width="stretch")
    st.caption("Em 2025 a diferença foi de 0,00%. Em 2024 a base supera o Anuário entre 0,05% e 0,14%, "
               "conforme o indicador. Os artefatos não identificam a causa da divergência.")

st.subheader("Quais registros exigem atenção?")
a, b = st.columns(2)
with a, st.container(border=True):
    st.markdown("**Localização e chaves históricas**")
    anos = ", ".join(f"{g['ano']} ({g['quantidade']})" for g in nulos["ids_por_ano"])
    conjuntos = metricas["totais_nacionais"]["tres_nulos"]
    st.write(f"{conjuntos} linhas têm UF, BR e km nulos simultaneamente em {anos}. "
             "Elas entram na série nacional e ficam fora dos recortes geográficos.")
    if t["km_nulo"] > conjuntos:
        st.write(f"Outras {t['km_nulo'] - conjuntos} linhas têm km ausente e mantêm a UF ou a BR.")
    st.write(f"Das {chaves['chaves']} chaves repetidas de ano e ID, {pre} "
             f"({percentual(100 * pre / chaves['chaves'], 0, False)}) pertencem ao BR-Brasil "
             f"e {chaves['chaves'] - pre} ao BAT. As {chaves['linhas']} linhas têm atributos distintos. "
             "Antes de cruzar com pessoas ou causas, verifique a granularidade para evitar dupla contagem.")
with b, st.container(border=True):
    st.markdown("**Coordenadas e trechos do BAT**")
    st.write(f"Em 2017, {hot['coordenadas_nulas_2017']} registros tiveram latitude ou longitude anulada. "
             "Pares fora do retângulo geográfico do Brasil também ficam fora das medianas.")
    st.write(f"Dos {numero(hot['bat_anos_completos'])} sinistros de 2017–2025, "
             f"{numero(hot['br_invalida'])} foram excluídos por BR inválida. Outros "
             f"{hot['excluidas_mediana_mapa']} sem coordenada válida contam nos trechos, "
             "mas não na localização dos pontos.")

with st.container(border=True):
    st.subheader("A ausência de dados muda com o sistema de registro")
    st.caption("Percentual de valores nulos sobre as linhas gravadas de cada ano. "
               "Até 2016, os cinco campos introduzidos no BAT têm ausência estrutural de 100%.")
    df = tabela("nulls_by_year")
    matriz = df.pivot(index="coluna", columns="ano", values="pct_nulos")
    contagem = df.pivot(index="coluna", columns="ano", values="nulos")
    fig = go.Figure(go.Heatmap(
        x=matriz.columns, y=matriz.index, z=matriz.to_numpy(), customdata=contagem.to_numpy(),
        xgap=1, ygap=1, colorscale=[[0, "#F0F5F6"], [.00001, "#A3DBD2"], [.01, "#50B6AE"],
                                    [.1, "#188382"], [1, ESCALA[-1]]],
        zmin=0, zmax=100, colorbar=dict(thickness=10, ticksuffix="%"),
        hovertemplate="<b>%{y} · %{x}</b><br>Nulos · %{customdata:,.0f}<br>Percentual · %{z:,.4f}%<extra></extra>",
    ))
    fig.update_xaxes(dtick=1, tickangle=-45, tickformat="d", showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    grafico(fig, 620)
    st.caption("A escala destaca percentuais pequenos. Passe o cursor nas células para ver os valores exatos.")
    with st.expander("Consultar percentuais por ano e coluna"):
        st.dataframe(matriz.map(lambda v: percentual(v, 4, sinal=False)), width="stretch")

st.subheader("Limites das comparações")
st.markdown("""
- **2015 · e-DAT.** A cobertura de sinistros sem vítimas mudou. Consulte também a série com vítimas.
- **2017 · mudança para o BAT.** Causas e tipos do BR-Brasil até 2016 pertencem a outra taxonomia. Os perfis e rankings usam apenas anos completos do BAT.
- **Ano parcial.** A comparação de 2026 usa os mesmos onze meses de 2025. O ano parcial fica fora da variação entre anos fechados.
- **Exposição ao tráfego.** Sem VMD ou fluxo, a frequência e as taxas por sinistro não estimam risco por veículo.
- **Geografia.** O CSV bruto não fornece o código IBGE de município. A chave de dois dígitos identifica apenas a UF. As medianas representam trechos aproximados.
""")
