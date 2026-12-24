"""Contrato dos arquivos de publicação. A navegação já é coberta por test_dashboard."""

import json

import pandas as pd
import pyarrow.parquet as pq

from src.analyze import ARTEFATOS, SAIDAS
from src.geo_dim import UFS


def test_pacote_de_publicacao():
    esperados = {"annual_sanity.parquet", "nulls_by_year.parquet", "quality_summary.json",
                 "br_ufs.geojson", *SAIDAS}
    arquivos = {p.relative_to(ARTEFATOS).as_posix(): p
                for p in ARTEFATOS.rglob("*") if p.is_file()}
    assert len(esperados) == 16
    assert arquivos.keys() == esperados
    assert sum(p.stat().st_size for p in arquivos.values()) < 25_000_000
    for nome, arquivo in arquivos.items():
        assert arquivo.stat().st_size > 0, nome
        if arquivo.suffix == ".parquet":
            assert pq.read_metadata(arquivo).num_rows > 0, nome
        elif arquivo.suffix == ".csv":
            assert not pd.read_csv(arquivo).empty, nome
        else:
            assert json.loads(arquivo.read_bytes()), nome


def test_correspondencia_geografica_por_ano():
    mapa = json.loads((ARTEFATOS / "br_ufs.geojson").read_bytes())
    codigos = [f["properties"]["codarea"] for f in mapa["features"]]
    referencia = {(u.uf, u.cod_ibge, u.regiao) for u in UFS}
    df = pd.read_parquet(ARTEFATOS / "uf_resumo_anual.parquet")
    assert len(codigos) == len(set(codigos)) == 27
    assert df.cod_ibge.isin(codigos).all()
    for ano, grupo in df.groupby("ano"):
        assert set(zip(grupo.uf, grupo.cod_ibge, grupo.regiao)) == referencia, ano


def test_periodos_e_contagens_publicadas():
    anual = pd.read_parquet(ARTEFATOS / "serie_anual_nacional.parquet")
    calendario = pd.read_parquet(ARTEFATOS / "annual_sanity.parquet").set_index("ano")
    assert calendario.duplicatas_exatas.eq(0).all()
    assert anual.ano.is_unique
    assert anual.eh_ano_completo.eq(anual.ano < 2026).all()
    for nome in ("serie_anual_nacional", "uf_resumo_anual", "serie_mensal_uf",
                 "perfil_fatores_uf", "hotspots_10km", "hotspots_20km", "causas_top_bat_uf"):
        df = pd.read_parquet(ARTEFATOS / f"{nome}.parquet")
        valores = df.filter(regex="^(mortos|feridos|feridos_leves|feridos_graves)$")
        assert valores.notna().all().all() and valores.ge(0).all().all(), nome
        if "eh_ano_completo" in df:
            assert df.eh_ano_completo.eq(df.ano.map(calendario.eh_ano_completo)).all(), nome
        if "faixa_km" in df:
            assert df.faixa_km.ge(0).all(), nome
        if "uso_solo" in df:
            assert set(df.uso_solo.dropna()) <= {"Urbano", "Rural", "Não Informado"}
