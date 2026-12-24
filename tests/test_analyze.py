"""Testes de invariantes dos agregados, sem acesso à rede ou aos CSVs individuais."""

import json

import duckdb
import pandas as pd
import pytest

from src import analyze, stats_models


def test_trechos_cortes_empates_e_mapa():
    with duckdb.connect() as con:
        # A BR 4 tem intensidade alta, mas não pode deslocar o ranking das BRs 1 a 3.
        con.execute("""
            CREATE VIEW bat_fechado AS
            SELECT 2017 AS ano, 'Sul' AS regiao, 'PR' AS uf, br, 20.0 AS km,
                   20 AS faixa_km_10, 20 AS faixa_km_20, 'Dupla' AS tipo_pista,
                   i > 0 AS coord_valida_br, CASE i WHEN 0 THEN 60 ELSE -25 END AS latitude,
                   -49 AS longitude, true AS com_vitima, peso AS mortos,
                   0 AS feridos_graves, 0 AS feridos_leves
            FROM (VALUES ('1',30,1), ('2',20,1), ('3',30,0), ('4',19,3), ('5',4,0),
                         ('0',6,1), ('000',6,1), (' ',6,1), (NULL,6,1)) AS dados(br,n,peso),
                 LATERAL range(n) AS serie(i)
        """)
        con.execute((analyze.ROOT / "sql/02_hotspots_trechos.sql").read_text(encoding="utf-8"))
        assert con.execute("""
            SELECT br, rank_brasil, rank_uf FROM hotspots_10km ORDER BY br
        """).fetchall() == [("1", 1, 1), ("2", 1, 1), ("3", 2, 2), ("4", None, None)]
        assert con.execute("""
            SELECT br, rank_brasil FROM hotspots_20km WHERE atende_corte_minimo ORDER BY br
        """).fetchall() == [("1", 1), ("3", 2)]
        assert con.execute("""
            SELECT ocorrencias, ocorrencias_com_coord, lat_mediana, indice_ponderado_100
            FROM hotspots_10km WHERE br='1'
        """).fetchall() == [(30, 29, -25, 1300)]
        assert con.execute("SELECT br_invalida, excluidas_mediana_mapa FROM auditoria_trechos").fetchall() == [(24, 5)]


def test_series_e_recortes_publicados():
    pasta = analyze.ARTEFATOS
    resumo = json.loads((pasta / "metrics_summary.json").read_bytes())
    with duckdb.connect() as con:
        for nome in analyze.ORDENS:
            con.read_parquet(str(pasta / f"{nome}.parquet")).create_view(nome)
            assert "id" not in con.table(nome).columns
        assert con.execute("SELECT sum(ocorrencias) FROM serie_anual_nacional").fetchall() == [(2262302,)]
        assert con.execute("""
            SELECT sum(ocorrencias), count(DISTINCT uf), count(DISTINCT cod_ibge) FROM uf_resumo_anual
        """).fetchall() == [(2262290, 27, 27)]
        assert con.execute("""
            SELECT ano, ocorrencias_ytd, mortos_ytd FROM serie_anual_nacional
            WHERE mes_fim = 11 ORDER BY ano
        """).fetchall() == [(2025, 65741, 5471), (2026, 67389, 5612)]
        for nome in ("serie_anual_nacional", "uf_resumo_anual"):
            assert con.execute(f"""
                SELECT count(*) FROM {nome} WHERE NOT eh_ano_completo
                AND (variacao_yoy_pct IS NOT NULL OR media_movel_3_anos IS NOT NULL)
            """).fetchall() == [(0,)]
        for nome in ("matriz_hora_dia_uf", "perfil_fatores_uf", "causas_top_bat_uf"):
            assert con.execute(f"SELECT sum(ocorrencias) FROM {nome}").fetchall() == [(632713,)]
    # Além das 12 ausências conjuntas, o ETL anulou 19 km negativos sem alterar UF ou BR.
    t = resumo["totais_nacionais"]
    assert t["uf_nula"] == t["br_nula"] == t["tres_nulos"] == 12
    assert t["algum_nulo"] == t["km_nulo"] == 31
    assert resumo["nulos_uf_br_km"]["mesmas_linhas"] is False
    assert sum(g["quantidade"] for g in resumo["nulos_uf_br_km"]["ids_por_ano"]) == 12
    assert resumo["chaves_repetidas"]["chaves"] == 35
    assert all(g["ano"] < 2017 for g in resumo["chaves_repetidas"]["por_ano"])
    assert len(resumo["achados_readme"]) == 5


def test_diagnosticos_logit():
    x = pd.DataFrame({"const": [1.0]*4, "fator": [0.0, 0.0, 1.0, 1.0]})
    misto = pd.Series([0, 1, 0, 1])
    assert stats_models.diagnosticar(x, misto)["vif_maximo"] == pytest.approx(1)
    with pytest.raises(ValueError, match="Separação"):
        stats_models.diagnosticar(x, pd.Series([0, 0, 1, 1]))
    with pytest.raises(ValueError, match="Separação"):
        stats_models.diagnosticar(x, pd.Series([0, 0, 0, 1]))
    with pytest.raises(ValueError, match="posto"):
        stats_models.diagnosticar(x.assign(copia=x.fator), misto)


def test_estimativas_e_amostras():
    pasta = analyze.ARTEFATOS
    meta = json.loads((pasta / "stats_meta.json").read_bytes())
    chi = pd.read_parquet(pasta / "stats_chi2.parquet").set_index("variavel")
    estimativas = pd.read_csv(pasta / "stats_logit_or.csv")
    assert meta["anos"] == list(range(2017, 2026))
    assert meta["n_efetivo"] == 632713 and meta["convergiu"]
    assert 0 < meta["pseudo_r2_mcfadden"] < 1
    assert len(meta["flags_tracado"]) == 13
    assert set(chi.index) == set(stats_models.FATORES)
    assert chi.loc["tipo_acidente", "descartados_nulos"] == 41
    assert chi.v_cramer.between(0, 1).all()
    assert estimativas.odds_ratio.between(estimativas.ic95_inf, estimativas.ic95_sup).all()
    assert not {"uf", "tracado_reta", "tipo_acidente"}.intersection(estimativas.variavel)
