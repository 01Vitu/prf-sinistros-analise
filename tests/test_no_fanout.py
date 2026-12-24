"""Reconciliar a causa principal com a fato, sem somar vítimas na ponte."""

import re

import duckdb

from src.analyze import ARTEFATOS, PROCESSADOS


def test_causas_bat_conservam_totais():
    with duckdb.connect() as con:
        con.read_parquet(str(ARTEFATOS / "causas_top_bat_uf.parquet")).create_view("causas")
        con.read_parquet(str(ARTEFATOS / "annual_sanity.parquet")).create_view("anual")
        esperado = con.execute("""
            SELECT sum(sinistros), sum(mortos), sum(feridos_graves),
                   sum(feridos_graves + feridos_leves)
            FROM anual WHERE ano >= 2017 AND eh_ano_completo
        """).fetchall()[0]
        # O agregado v1 só publica feridos graves. Conferir também o total se adicionado.
        campos = ["ocorrencias", "mortos", "feridos_graves"]
        if "feridos" in con.table("causas").columns:
            campos.append("feridos")
        somas = ", ".join(f"sum({coluna})" for coluna in campos)
        assert con.execute(f"SELECT {somas} FROM causas").fetchall()[0] == esperado[:len(campos)]
        chave = "regiao, uf, tipo_pista, causa_acidente"
        assert not con.execute(f"SELECT 1 FROM causas GROUP BY {chave} HAVING count(*) > 1").fetchall()

        fato = PROCESSADOS / "fato_ocorrencias.parquet"
        if fato.is_file():
            con.read_parquet(str(fato)).create_view("fato")
            # Conferir todos os grupos, inclusive os feridos leves ausentes do arquivo publicado.
            con.execute(f"""
                CREATE TEMP VIEW grupos AS
                SELECT {chave}, count(*) AS ocorrencias, sum(mortos) AS mortos,
                       sum(feridos_graves) AS feridos_graves, sum(feridos) AS feridos
                FROM fato WHERE eh_periodo_bat AND eh_ano_completo GROUP BY ALL
            """)
            colunas = f"{chave}, ocorrencias, mortos, feridos_graves"
            assert not con.execute(f"""
                (SELECT {colunas} FROM grupos EXCEPT ALL SELECT {colunas} FROM causas)
                UNION ALL
                (SELECT {colunas} FROM causas EXCEPT ALL SELECT {colunas} FROM grupos)
            """).fetchall()
            assert con.execute("""
                SELECT sum(ocorrencias), sum(mortos), sum(feridos_graves), sum(feridos) FROM grupos
            """).fetchall()[0] == esperado


def test_ponte_sem_vitimas_e_juncao_por_chave_unica():
    ponte = PROCESSADOS / "bridge_causas_tipos.parquet"
    with duckdb.connect() as con:
        if ponte.is_file():
            con.read_parquet(str(ponte)).create_view("ponte")
            con.read_parquet(str(PROCESSADOS / "fato_ocorrencias.parquet")).create_view("fato")
        else:
            # Exercitar também no MVP, com duas causas na mesma ocorrência e id reutilizado.
            con.execute("""
                CREATE VIEW ponte AS FROM (VALUES (2018, 1, 'A'), (2018, 1, 'B'))
                    AS p(ano, id, causa);
                CREATE VIEW fato AS FROM (VALUES (2018, 1, 1, 2), (2019, 1, 2, 3))
                    AS f(ano, id, mortos, feridos)
            """)
        campos = con.table("ponte").columns
        assert {"ano", "id"} <= set(campos)
        assert not [c for c in campos if re.search(r"vitima|mort[oa]|ferid[oa]|obito", c, re.I)]
        # Um JOIN com as linhas detalhadas multiplicaria a fato. Usar a projeção
        # única para enriquecimento e EXISTS como referência para filtragem.
        con.execute("CREATE VIEW chaves AS SELECT DISTINCT ano, id FROM ponte")
        totais = "SELECT count(*), sum(f.mortos), sum(f.feridos) FROM fato f"
        assert con.execute(totais + " LEFT JOIN chaves USING (ano, id)").fetchall() == con.execute(totais).fetchall()
        assert con.execute(totais + " JOIN chaves USING (ano, id)").fetchall() == con.execute(
            totais + " WHERE EXISTS (SELECT 1 FROM ponte p WHERE p.ano=f.ano AND p.id=f.id)"
        ).fetchall()
