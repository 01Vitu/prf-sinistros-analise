import csv
import json

import duckdb
import pytest

from src import etl, profile_raw
from src.geo_dim import UFS


def escrever(raw, nome, colunas, linhas):
    caminho = raw / nome
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="cp1252", newline="") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        escritor.writerow(colunas.split())
        escritor.writerows(linhas)


def test_etl_integrado(tmp_path):
    raw = tmp_path / "data/raw"
    colunas = ("id data_inversa dia_semana horario uf br km municipio causa_acidente tipo_acidente "
               "classificacao_acidente fase_dia sentido_via condicao_metereologica tipo_pista "
               "tracado_via uso_solo pessoas mortos feridos_leves feridos_graves ilesos ignorados feridos veiculos")
    base = ["1", "15/01/2011", "Sábado", "09:03:21", "SP", " 010 ", "(null)", "A",
            " Causa ", " Tipo ", "NA", "Dia", "A", "Sol", "Dupla", "Curva",
            "Rural", 2, 0, 1, 0, 1, 0, 1, 1]
    antiga = base + [1999]
    escrever(raw, "ocorrencia/datatran2011.csv", colunas + " ano", [antiga, antiga])
    ano16 = [*base]
    ano16[1], ano16[6] = "31/12/16", "21,4"
    escrever(raw, "ocorrencia/datatran2016.csv", colunas, [ano16])
    bat = [*base, "-7720000", "-47,3", "R", "D", "U"]
    bat[1], bat[4], bat[6] = "2017-01-01", "XX", "12,5"
    bat[15], bat[16], bat[23] = "Aclive;Reta", "Sim", 2
    outro = [*bat]
    outro[25] = "-22,3"
    outro[4] = "SP"
    divergente = [*outro]
    divergente[1] = "2016-12-30"
    escrever(raw, "ocorrencia/datatran2017.csv",
             colunas.replace("condicao_metereologica", "condição_meteorologica")
             + " latitude longitude regional delegacia uop", [bat, outro, divergente])
    assert profile_raw.main(raw, tmp_path / "reports") == 0
    escrever(raw, "pessoa/pessoa2017.csv", "id pesid data_inversa", [[1, 2, "2017-01-01"]])
    escrever(raw, "causas_tipos/causas_tipos2017.csv",
             "id pesid causa_principal mortos feridos_leves feridos_graves feridos",
             [[1, 2, "A", 0, 1, 2, 3], [1, 2, "B", 0, 1, 2, 3]])
    originais = {f: f.read_bytes() for f in raw.rglob("*.csv")}
    resumo = etl.executar(tmp_path)
    assert all(f.read_bytes() == conteudo for f, conteudo in originais.items())
    t = resumo["totais"]
    assert (t["lidas"], t["gravadas"], t["duplicatas_exatas"]) == (6, 5, 1)
    assert t["datas_divergentes"] == 1 and t["excesso_ano_id_final"] == 2
    assert t["uf_invalida"] == 1 and t["lat_anuladas"] == 1
    assert t["divergencias_feridos"] == 3 and t["km_nulo"] == 1
    pasta = tmp_path / "data/processed"
    with duckdb.connect() as con:
        con.read_parquet(str(pasta / "fato_ocorrencias.parquet")).create_view("f")
        assert con.execute("""SELECT dia_semana, hora, km, br, regional, cod_ibge, causa_acidente,
                               tipo_acidente, condicao_meteorologica FROM f WHERE ano=2011""").fetchall()[0] == (
            "sábado", 9, None, "010", None, "35", "Causa", "Tipo", "Sol")
        assert con.execute("""SELECT faixa_km_20, dia_ano, taxonomia_causa FROM f
                              WHERE ano=2016 AND km=21.4""").fetchall()[0] == (20, 366, "BR-Brasil")
        assert con.execute("""SELECT count(*) FROM f WHERE ano=2017 AND tracado_reta AND tracado_aclive
                              AND uso_solo='Urbano' AND coord_valida_br AND NOT eh_ano_completo""").fetchall()[0] == (1,)
        bridge = con.read_parquet(str(pasta / "bridge_causas_tipos.parquet"))
        assert bridge.columns == ["id", "pesid", "causa_principal"] and len(bridge.fetchall()) == 2
        assert (pasta / "fato_pessoas.parquet").exists()


def test_inventario_obrigatorio(tmp_path):
    escrever(tmp_path / "data/raw", "ocorrencia/datatran2016.csv", "id km", [[1, 2]])
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports/raw_schema_inventory.json").write_text(json.dumps({"arquivos": []}))
    with pytest.raises(ValueError, match="inventário"):
        etl.executar(tmp_path)


def test_km_na_fato_real():
    arquivo = etl.ROOT / "data/processed/fato_ocorrencias.parquet"
    if not arquivo.is_file():
        pytest.skip("A fato individual não é versionada. Execute src/etl.py para validá-la.")

    with duckdb.connect() as con:
        con.read_parquet(str(arquivo)).create_view("fato")
        invalidos, nulos, originais, convertidos, faixas_indevidas = con.execute("""
            SELECT countif(km IS NOT NULL AND (km < 0 OR NOT isfinite(km))),
                   countif(km IS NULL),
                   countif(km IS NULL AND uf IS NULL AND br IS NULL),
                   countif(km IS NULL AND uf IS NOT NULL AND br IS NOT NULL AND ano < 2017),
                   countif(km IS NULL AND (faixa_km_10 IS NOT NULL OR faixa_km_20 IS NOT NULL))
            FROM fato
        """).fetchone()
    assert invalidos == 0
    assert (nulos, originais, convertidos) == (31, 12, 19)
    assert faixas_indevidas == 0


def test_contrato_fato_27_ufs(tmp_path):
    """Executa o ETL real em dados sintéticos, inclusive num clone sem a fato local."""
    raw = tmp_path / "data/raw"
    campos = ("id data_inversa dia_semana horario uf br km municipio causa_acidente tipo_acidente "
              "classificacao_acidente fase_dia sentido_via condicao_metereologica tipo_pista "
              "tracado_via uso_solo pessoas mortos feridos_leves feridos_graves ilesos ignorados feridos veiculos")
    for ano, formato in [(2016, "%d/%m/%y"), (2017, "%Y-%m-%d"), (2026, "%Y-%m-%d")]:
        linhas = []
        for i, uf in enumerate(UFS):
            data = f"01/01/{ano % 100}" if formato == "%d/%m/%y" else f"{ano}-01-01"
            if i == 0:
                data = {2016: "31/12/16", 2017: "2017-12-31", 2026: "2026-11-30"}[ano]
            km = ["-870,3", "0", "(null)", "NaN", "inf", "21,4"][i % 6]
            solo = "Rural" if ano < 2017 else ["Sim", "Não", "Não Informado", ""][i % 4]
            linhas.append([i, data, "", "08:00:00", uf.uf, "010", km, "A", "B", "C", "D",
                           "Dia", "Crescente", "Sol", "Dupla", "Reta", solo, 3, 1, 1, 1, 0, 0, 2, 1])
        escrever(raw, f"ocorrencia/datatran{ano}.csv", campos, linhas)
    assert profile_raw.main(raw, tmp_path / "reports") == 0
    etl.executar(tmp_path)
    with duckdb.connect() as con:
        con.read_parquet(str(tmp_path / "data/processed/fato_ocorrencias.parquet")).create_view("f")
        assert con.execute("SELECT count(*), count(DISTINCT f) FROM f").fetchall() == [(81, 81)]
        assert con.execute("SELECT DISTINCT km FROM f ORDER BY km NULLS LAST").fetchall() == [
            (0.0,), (21.4,), (None,)
        ]
        assert con.execute("SELECT count(*) FROM f WHERE km IS NULL AND faixa_km_10 IS NOT NULL").fetchall() == [(0,)]
        assert set(con.execute("SELECT DISTINCT uf, regiao FROM f").fetchall()) == {
            (u.uf, u.regiao) for u in UFS
        }
        assert set(con.execute("SELECT DISTINCT uso_solo FROM f").fetchall()) == {
            ("Rural",), ("Urbano",), ("Não Informado",), (None,)
        }
        assert con.execute("SELECT DISTINCT ano, eh_periodo_bat, eh_ano_completo FROM f ORDER BY ano").fetchall() == [
            (2016, False, True), (2017, True, True), (2026, True, False)
        ]
