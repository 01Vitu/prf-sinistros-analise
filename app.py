"""Painel nacional da PRF. Inicie com streamlit run app.py."""

import streamlit as st

from src.geo_dim import UFS
from src.ui_data import tabela

st.set_page_config(page_title="Sinistros em rodovias federais · PRF", layout="wide",
                   initial_sidebar_state="expanded")
st.html("""
<style>
[data-testid="stMetricValue"] {
    font-size:clamp(1.25rem, 1.85vw, 2rem); letter-spacing:-.04em; font-weight:640;
    font-variant-numeric:tabular-nums; color:#104854
}
[data-testid="stMainBlockContainer"] {padding-top:3.7rem; max-width:1660px}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding-top:1rem}
[data-testid="stMain"] h1 {font-size:2rem; letter-spacing:-.04em; padding:.2rem 0}
[data-testid="stMain"] h3 {font-size:1.13rem; letter-spacing:-.015em; padding:.2rem 0}
.prf-label {color:#116c71;font-size:.73rem;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.prf-compare {width:100%;font-variant-numeric:tabular-nums;font-size:.88rem}
.prf-compare td,.prf-compare th {border:0!important;border-bottom:1px solid #e3ecee!important;
    padding:.85rem .18rem!important;text-align:right}
.prf-compare th {font-weight:550;color:#546d76}
.prf-compare td:first-child,.prf-compare th:first-child {text-align:left}
</style>
""")
pagina = st.navigation({"Rodovias federais · PRF": [
    st.Page("app_pages/01_visao_macro.py", title="Visão Macro & Brasil", icon=":material/monitoring:", default=True),
    st.Page("app_pages/02_hotspots_br.py", title="Hotspots BR/km", icon=":material/route:"),
    st.Page("app_pages/03_severidade_fatores.py", title="Severidade & Estatística", icon=":material/analytics:"),
    st.Page("app_pages/04_qualidade_metodologia.py", title="Qualidade & Metodologia", icon=":material/fact_check:"),
]})
anual = tabela("serie_anual_nacional")
anos = anual.loc[anual.eh_ano_completo, "ano"]
faixa = int(anos.min()), int(anos.max())
parcial = anual.loc[~anual.eh_ano_completo].iloc[-1]


def limpar():
    st.session_state.update(anos=faixa, parcial=False, regioes=[], ufs=[], pistas=[])


with st.sidebar:
    st.subheader("Filtros")
    st.slider("Anos fechados", *faixa, value=faixa, key="anos")
    st.toggle(f"Incluir ano parcial ({parcial.ano} — até {parcial.data_max:%d/%m})", key="parcial")
    regioes = st.multiselect("Região", sorted({u.regiao for u in UFS}), key="regioes", placeholder="Todo o Brasil")
    disponiveis = sorted(u.uf for u in UFS if not regioes or u.regiao in regioes)
    atuais = st.session_state.get("ufs", [])
    if not set(atuais).issubset(disponiveis):
        st.session_state.ufs = [uf for uf in atuais if uf in disponiveis]
    st.multiselect("UF", disponiveis, key="ufs", placeholder="Todas as UFs disponíveis")
    pistas = sorted(tabela("uf_resumo_anual").tipo_pista.dropna().unique())
    st.multiselect("Tipo de pista", pistas, key="pistas", placeholder="Todas as pistas")
    st.button("Limpar filtros", icon=":material/restart_alt:", on_click=limpar, width="stretch")
    st.caption("Fonte · Dados abertos da PRF e malha do IBGE")
    st.caption(f"Último registro em {parcial.data_max:%d/%m/%Y}")

pagina.run()
