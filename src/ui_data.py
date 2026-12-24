"""Leitura local, filtros e cálculos compartilhados pelo painel da PRF."""

import json
import math
from pathlib import Path

import pandas as pd
import streamlit as st

from src.geo_dim import UFS

ARTEFATOS = Path(__file__).resolve().parents[1] / "data" / "artifacts"
FEATURE_ID = "properties.codarea"
NOMES = {u.uf: u.nome_uf for u in UFS}
MEDIDAS = ["ocorrencias", "com_vitima", "mortos", "feridos_graves"]
METRICAS = {
    "Sinistros": "ocorrencias", "Mortos": "mortos", "Mortos/100 sinistros": "letalidade",
    "Mortos/100 com vítima": "mortos_por_100_com_vitima",
}
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]


@st.cache_data(max_entries=16)
def tabela(nome):
    if nome == "stats_logit_or":
        return pd.read_csv(ARTEFATOS / "stats_logit_or.csv")
    return pd.read_parquet(ARTEFATOS / f"{nome}.parquet")


@st.cache_data(max_entries=16)
def resumo(nome):
    return json.loads((ARTEFATOS / f"{nome}.json").read_bytes())


def _pontos(coordenadas):
    if isinstance(coordenadas[0], (int, float)):
        yield coordenadas[:2]
    else:
        for parte in coordenadas:
            yield from _pontos(parte)


@st.cache_data(max_entries=16)
def malha():
    geo = json.loads((ARTEFATOS / "br_ufs.geojson").read_bytes())
    limites = {}
    for feature in geo["features"]:
        x, y = zip(*_pontos(feature["geometry"]["coordinates"]))
        limites[feature["properties"]["codarea"]] = (min(x), min(y), max(x), max(y))
    if set(limites) != {u.cod_ibge for u in UFS}:
        raise ValueError("A malha não cobre as 27 UFs da dimensão geográfica.")
    return geo, limites


def camera(leste_oeste, norte_sul):
    """Centro dos extremos e zoom em escala Web Mercator, com margem para os controles."""
    oeste, leste = min(leste_oeste), max(leste_oeste)
    sul, norte = min(norte_sul), max(norte_sul)
    centro = {"lon": (oeste + leste) / 2, "lat": (norte + sul) / 2}
    altura = (norte - sul) / math.cos(math.radians(centro["lat"]))
    amplitude = max(leste - oeste, altura * 1.15, 0.18)
    return centro, min(10.0, math.log2(260 / amplitude))


def camera_ufs(codigos, limites):
    caixas = [limites[c] for c in codigos]
    return camera([x for x1, _, x2, _ in caixas for x in (x1, x2)],
                  [y for _, y1, _, y2 in caixas for y in (y1, y2)])


def numero(valor, casas=0, sinal=False):
    if pd.isna(valor):
        return "—"
    prefixo = "+" if sinal and valor > 0 else ""
    return prefixo + f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


def percentual(valor, casas=2, sinal=True):
    return "—" if pd.isna(valor) else numero(valor, casas, sinal) + "%"


def taxa(numerador, denominador):
    return 100 * numerador / denominador if denominador else None


def variacao(atual, anterior):
    return taxa(atual - anterior, anterior) if anterior else None


def filtrar(df, *, periodo=False, pista="tipo_pista"):
    s = st.session_state
    if periodo:
        inicio, fim = s.anos
        df = df[df.ano.between(inicio, fim) | (~df.eh_ano_completo & s.parcial)]
    for coluna, selecao in (("regiao", s.regioes), ("uf", s.ufs), (pista, s.pistas)):
        if coluna and selecao:
            df = df[df[coluna].isin(selecao)]
    return df


def agrupar(df, chaves):
    """Recalcular as taxas como razões dos totais, inclusive quando várias UFs são selecionadas."""
    g = df.groupby(chaves, dropna=False, as_index=False)[MEDIDAS].sum()
    g["letalidade"] = 100 * g.mortos / g.ocorrencias.where(g.ocorrencias > 0)
    g["mortos_por_100_com_vitima"] = 100 * g.mortos / g.com_vitima.where(g.com_vitima > 0)
    return g


def serie_macro():
    s = st.session_state
    uf = filtrar(tabela("uf_resumo_anual"), periodo=True)
    if s.regioes or s.ufs or s.pistas:
        serie = agrupar(uf, ["ano", "eh_ano_completo"])
    else:
        nacional = tabela("serie_anual_nacional")
        serie = nacional[nacional.ano.between(*s.anos) | (~nacional.eh_ano_completo & s.parcial)]
    return serie.sort_values("ano"), uf


def comparativo():
    dados = filtrar(tabela("serie_mensal_uf"), pista=None)
    janela = resumo("metrics_summary")["comparativo_ytd"]
    anos = [janela["ano_anterior"], janela["ano_atual"]]
    periodos = dados[dados.ano.isin(anos) & (dados.mes <= janela["mes_fim"])]
    return periodos.groupby("ano")[["ocorrencias", "com_vitima", "mortos"]].sum().reindex(anos)


def ranquear(df, metrica, corte, por_uf):
    """Ranks densos dentro do recorte atual. Preservar os dois ranks originais da Fase 2."""
    dados = df.loc[df.ocorrencias >= corte].copy()
    dados["posicao"] = dados[metrica].rank(method="dense", ascending=False).astype(int)
    dados["posicao_uf"] = dados.groupby("uf")[metrica].rank(method="dense", ascending=False).astype(int)
    ordem = ["posicao_uf", "posicao"] if por_uf else ["posicao"]
    return dados.sort_values([*ordem, "ocorrencias", "uf", "br", "faixa_km"],
                             ascending=[True] * len(ordem) + [False, True, True, True])
