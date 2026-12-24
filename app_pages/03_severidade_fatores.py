"""Padrões temporais, categorias do BAT e inferência estatística nacional."""

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from src.ui_charts import CALOR, ESCALA, LARANJA, PETROLEO, VERDE, barras, cards, grafico, titulo
from src.ui_data import DIAS, agrupar, filtrar, numero, percentual, resumo, tabela, taxa

titulo("Severidade & Estatística", "BAT · 2017–2025 · Anos completos agrupados. Região, UF e pista "
       "filtram os gráficos descritivos. O controle de anos não altera essas agregações.")
perfil = filtrar(tabela("perfil_fatores_uf"))
if not perfil.empty:
    total = perfil.ocorrencias.sum()
    cards([("Sinistros", numero(total)), ("Graves ou fatais", numero(perfil.grave_ou_fatal.sum())),
           ("Parcela grave ou fatal", percentual(taxa(perfil.grave_ou_fatal.sum(), total), sinal=False)),
           ("Mortos/100 sinistros", numero(taxa(perfil.mortos.sum(), total), 2))])

    with st.container(border=True):
        st.subheader("Em quais dias e horários o padrão muda?")
        modo = st.segmented_control("Métrica da matriz", ["Volume", "Letalidade"], default="Volume",
                                    required=True, label_visibility="collapsed")
        temporal = agrupar(filtrar(tabela("matriz_hora_dia_uf")), ["dia_semana", "hora"])

        def matriz(coluna):
            return temporal.pivot(index="dia_semana", columns="hora", values=coluna).reindex(
                index=DIAS, columns=range(24)).to_numpy()

        fig = go.Figure(go.Heatmap(
            z=matriz("ocorrencias" if modo == "Volume" else "letalidade"),
            y=[d.capitalize() for d in DIAS], x=list(range(24)), xgap=2, ygap=2,
            colorscale=ESCALA if modo == "Volume" else CALOR,
            customdata=np.stack([matriz("ocorrencias"), matriz("mortos"), matriz("letalidade")], axis=-1),
            hoverongaps=False, hovertemplate=(
                "<b>%{y} · %{x}h</b><br>Sinistros · %{customdata[0]:,.0f}<br>"
                "Mortos · %{customdata[1]:,.0f}<br>Mortos/100 · %{customdata[2]:,.2f}<extra></extra>"),
            colorbar=dict(thickness=10, len=.9, title="Sinistros" if modo == "Volume" else "Mortos/100"),
        ))
        fig.update_yaxes(autorange="reversed", showgrid=False)
        fig.update_xaxes(dtick=1, ticksuffix="h", showgrid=False)
        grafico(fig, 300)
        st.caption("Hora registrada pela PRF. Células em branco indicam ausência de registros. "
                   "Poucos sinistros podem elevar a letalidade de uma célula.")

    st.subheader("Como a gravidade varia entre pistas e ambientes?")
    medida = st.segmented_control("Indicador das barras", ["Sinistros", "Mortos/100", "Graves ou fatais (%)"],
                                  default="Graves ou fatais (%)", required=True, label_visibility="collapsed")
    st.caption("Graves ou fatais incluem ocorrências com ao menos uma morte ou ferimento grave. "
               "Os dez tipos e causas mais frequentes são selecionados por volume.")

    def comparar(df, por, nome, cor):
        grupos = df.assign(**{por: df[por].replace("", "Não informado").fillna("Não informado")})
        g = grupos.groupby(por, as_index=False)[["ocorrencias", "mortos", "grave_ou_fatal"]].sum()
        g = g.nlargest(10, "ocorrencias")
        g["Mortos/100"] = g.mortos * 100 / g.ocorrencias
        g["Graves ou fatais (%)"] = g.grave_ou_fatal * 100 / g.ocorrencias
        g["Sinistros"] = g.ocorrencias
        with st.container(border=True):
            st.subheader(nome)
            grafico(barras(g, por, medida, medida, 0 if medida == "Sinistros" else 2, cor),
                    max(185, len(g) * 40))

    a, b = st.columns(2)
    with a:
        comparar(perfil, "tipo_pista", "Tipo de pista", PETROLEO)
    with b:
        comparar(perfil, "uso_solo", "Urbano e rural", VERDE)
    with a:
        comparar(perfil, "tipo_acidente", "Principais tipos de acidente", PETROLEO)
    with b:
        comparar(filtrar(tabela("causas_top_bat_uf")), "causa_acidente", "Principais causas", VERDE)
    st.caption("Uma causa principal por ocorrência, sem multiplicar linhas por causas secundárias. "
               "A taxonomia do BAT não é comparável à do BR-Brasil até 2016.")
else:
    st.info("Sem registros do BAT para a combinação de filtros. Os resultados nacionais permanecem disponíveis.")

st.divider()
st.subheader("Quais fatores estão associados a desfechos graves ou fatais?")
st.caption("Modelo nacional fixo · Brasil, 2017–2025. Os testes e o modelo abaixo independem de todos os filtros laterais.")
meta = resumo("stats_meta")
cards([("N efetivo", numero(meta["n_efetivo"])), ("Descartes por nulo", numero(meta["descartados_nulos"])),
       ("VIF máximo", numero(meta["diagnosticos"]["vif_maximo"], 2)),
       ("Pseudo-R² de McFadden", numero(meta["pseudo_r2_mcfadden"], 4))])
rotulos = {"regiao": "Região", "tipo_pista": "Tipo de pista", "uso_solo": "Uso do solo", "fase_dia": "Fase do dia",
           "condicao_meteorologica": "Condição meteorológica", "tipo_acidente": "Tipo de acidente",
           "eh_fim_semana": "Fim de semana", "tracado_curva": "Curva", "tracado_aclive": "Aclive",
           "tracado_declive": "Declive", "tracado_em_obras": "Em obras", "tracado_intersecao_de_vias": "Interseção de vias"}
chi = tabela("stats_chi2").sort_values("v_cramer", ascending=False)
with st.container(border=True):
    st.subheader("O tipo de acidente tem a maior associação isolada")
    st.dataframe({
        "Fator": chi.variavel.map(rotulos).tolist(), "N": chi.n.map(numero).tolist(),
        "Qui-quadrado": chi.chi2.map(lambda v: numero(v, 2)).tolist(), "GL": chi.gl.tolist(),
        "Valor p": ["< 0,001" if p < .001 else numero(p, 3) for p in chi.p_valor],
        "V de Cramér": chi.v_cramer.map(lambda v: numero(v, 4)).tolist(),
    }, hide_index=True, width="stretch")
    st.caption("Qui-quadrado de Pearson. V de Cramér varia de 0 a 1 e mede a intensidade da associação. "
               "O teste de tipo exclui 41 rótulos vazios. Uma célula de condição meteorológica tem frequência esperada abaixo de 5.")

with st.container(border=True):
    st.subheader("Razões de chances ajustadas · IC de 95%")
    st.caption("Logit binomial com controle por região. A linha em 1 indica chances iguais à referência. "
               "Valores à direita indicam maior chance de desfecho grave ou fatal entre os sinistros registrados.")
    estimativas = tabela("stats_logit_or").query("termo != 'const'").sort_values("odds_ratio")
    rotulo = [f"{r.categoria} × {r.referencia}" if r.categoria != "Sim"
              else rotulos[r.variavel] + " × ausência" for r in estimativas.itertuples()]
    cor = [LARANJA if r.ic95_inf > 1 else PETROLEO if r.ic95_sup < 1 else "#899DA4"
           for r in estimativas.itertuples()]
    fig = go.Figure(go.Scatter(
        x=estimativas.odds_ratio, y=rotulo, mode="markers", marker=dict(color=cor, size=9),
        error_x=dict(type="data", symmetric=False, array=estimativas.ic95_sup - estimativas.odds_ratio,
                     arrayminus=estimativas.odds_ratio - estimativas.ic95_inf, color="#587681", thickness=1.4),
        customdata=estimativas[["ic95_inf", "ic95_sup", "p_valor"]].assign(
            p_valor=estimativas.p_valor.map(lambda v: "< 0,001" if v < .001 else numero(v, 3))).to_numpy(),
        hovertemplate=("<b>%{y}</b><br>OR · %{x:,.3f}<br>IC 95% · %{customdata[0]:,.3f} a "
                       "%{customdata[1]:,.3f}<br>Valor p · %{customdata[2]}<extra></extra>"),
    ))
    fig.add_vline(x=1, line_dash="dot", line_color=PETROLEO)
    fig.update_xaxes(title="Razão de chances (OR)", tickformat=".2f")
    fig.update_yaxes(type="category", showgrid=True)
    grafico(fig, 710)
    st.caption("As barras mostram os intervalos de confiança. Cinza indica intervalo que inclui 1. "
               "Granizo, neve e vento foram agrupados em Outros por representarem, individualmente, menos de 0,5% da amostra.")
    st.markdown("**Como interpretar o ajuste**")
    st.write("O pseudo-R² de McFadden compara a verossimilhança do modelo com a de um modelo só com "
             "intercepto. O valor próximo de 0,026 indica ganho limitado de ajuste. Ele não equivale a "
             "uma porcentagem da variância explicada.")
    st.write("O modelo exclui o tipo de acidente por desenho. Também faltam velocidade, tipo de veículo por "
             "envolvido, uso de cinto ou capacete e volume médio diário de tráfego (VMD). Essas lacunas "
             "podem limitar a explicação da gravidade. As associações ajustadas não permitem concluir "
             "causalidade ou estimar risco por veículo.")
