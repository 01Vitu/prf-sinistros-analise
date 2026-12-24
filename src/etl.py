"""Fase 1. Execute com .venv\\Scripts\\python.exe src\\etl.py a partir do projeto."""

import csv
import json
import re
import tempfile
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.csv as arrow_csv

if __package__:
    from .geo_dim import UFS
    from .profile_raw import normalizar, perfilar
else:
    from geo_dim import UFS
    from profile_raw import normalizar, perfilar


ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
ANUARIO = "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/diest-arquivos/anuario-2025_final.html/@@display-file/file#page=13"
METRICAS = ("sinistros", "feridos_leves", "feridos_graves", "mortos")
OFICIAL = {2024: (73156, 64182, 20344, 6160), 2025: (72529, 63532, 20018, 6043)}
CAMPOS_BAT = ("latitude", "longitude", "regional", "delegacia", "uop")
CRITICAS = (
    "id", "data_inversa", "horario", "uf", "cod_ibge", "br", "km", "municipio",
    "causa_acidente", "tipo_acidente", "classificacao_acidente", "condicao_meteorologica",
    "tracado_via", "uso_solo", "mortos", "feridos", "feridos_leves", "feridos_graves",
    *CAMPOS_BAT,
)


def literal(texto):
    return "'" + str(texto).replace("'", "''") + "'"


def registros(con, sql):
    resultado = con.execute(sql)
    nomes = [c[0] for c in resultado.description]
    return [dict(zip(nomes, linha)) for linha in resultado.fetchall()]


def canonico(coluna):
    nome = normalizar(coluna)
    return "condicao_meteorologica" if nome == "condicao_metereologica" else nome


def fontes(raiz):
    raw = raiz / "data/raw"
    inventario = json.loads((raiz / "reports/raw_schema_inventory.json").read_bytes())
    indice = {f["arquivo"]: f for f in inventario["arquivos"]}
    grupos = {}
    for tipo in ("ocorrencia", "pessoa", "causas_tipos"):
        arquivos = sorted(p for p in (raw / tipo).rglob("*") if p.is_file() and p.suffix.lower() == ".csv")
        if tipo == "ocorrencia":
            esperados = {k for k in indice if k.startswith("ocorrencia/")}
            if not arquivos or esperados != {p.relative_to(raw).as_posix() for p in arquivos}:
                raise ValueError("Ocorrências divergentes do inventário. Execute src/profile_raw.py.")
        for caminho in arquivos:
            chave = caminho.relative_to(raw).as_posix()
            # Bases opcionais podem ter chegado depois da Fase 0.
            perfil = indice.get(chave) or perfilar(caminho, raw)
            if perfil["tipo"] != tipo or perfil["linhas_irregulares"]:
                raise ValueError(f"{chave}: tipo ou largura incompatível. Revise o inventário.")
            grupos.setdefault(tipo, []).append((caminho, perfil))
    return grupos


def ler_csv(caminho, perfil):
    colunas = perfil["colunas"]
    enc, sep = perfil["encoding"], perfil["separador"]
    with caminho.open(encoding=enc, newline="") as entrada:
        if next(csv.reader(entrada, delimiter=sep)) != colunas:
            raise ValueError(f"{caminho.name}: cabeçalho diferente do inventário.")
    nomes = [canonico(c) for c in colunas]
    if len(set(nomes)) != len(nomes) or "" in nomes:
        raise ValueError(f"{caminho.name}: nomes de coluna ambíguos.")
    # Arrow decodifica CP1252 sem extensões DuckDB e sem tocar nos arquivos originais.
    tabela = arrow_csv.read_csv(
        caminho,
        read_options=arrow_csv.ReadOptions(encoding=enc),
        parse_options=arrow_csv.ParseOptions(delimiter=sep, newlines_in_values=True),
        convert_options=arrow_csv.ConvertOptions(column_types={c: pa.string() for c in colunas}),
    )
    if tabela.num_rows != perfil["total_linhas"]:
        raise ValueError(f"{caminho.name}: contagem diferente do inventário.")
    return tabela.rename_columns(nomes)


def carregar(con, tipo, arquivos):
    tabelas = []
    for i, (caminho, perfil) in enumerate(arquivos):
        tabela = ler_csv(caminho, perfil)
        con.register("leitura", tabela)
        nomes = tabela.column_names
        excluir, extras = [], []
        origem = "leitura"
        if tipo == "ocorrencia":
            anos = re.findall(r"(?<!\d)20\d{2}(?!\d)", caminho.stem)
            if len(anos) != 1 or int(anos[0]) != perfil["ano"]:
                raise ValueError(f"{caminho.name}: ano do arquivo ambíguo ou diferente do inventário.")
            # Igualdade integral dos campos originais, inclusive ano quando presente.
            origem = "(SELECT *, count(*) AS _n FROM leitura GROUP BY ALL)"
            extras.append(f"{int(anos[0])} AS _ano_arquivo")
            extras.extend(f"NULL::VARCHAR AS {c}" for c in CAMPOS_BAT if c not in nomes)
        if "data_inversa" in nomes:
            formatos = perfil["data_inversa"]["formatos"]
            if len(formatos) != 1:
                raise ValueError(f"{caminho.name}: formato de data ambíguo.")
            excluir.append("data_inversa")
            if "ano" in nomes:
                excluir.append("ano")
            extras.append(f"strptime(trim(data_inversa), {literal(formatos[0])})::DATE AS data_inversa")
        if "km" in nomes:
            excluir.append("km")
            decimais = perfil["separador_decimal_km"]
            if decimais not in ([], ["."], [","]):
                raise ValueError(f"{caminho.name}: separadores decimais mistos.")
            valor = "replace(trim(km), ',', '.')" if decimais == [","] else "trim(km)"
            numero = f"try_cast({valor} AS DOUBLE)"
            # Manter a ocorrência e a amostra bruta para a auditoria, sem inferir o km pelo módulo.
            extras.append(f"CASE WHEN isfinite({numero}) AND {numero} >= 0 THEN {numero} END AS km")
            if tipo == "ocorrencia":
                extras.append("km AS _km_original")
        if tipo == "causas_tipos":
            excluir.extend(c for c in nomes if re.search(r"mort[oa]|ferid[oa]|obito|vitima", c))
        campos = "*" + (f" EXCLUDE ({', '.join(excluir)})" if excluir else "")
        tabela_sql = f"parte_{tipo}_{i}"
        con.execute(f"CREATE TEMP TABLE {tabela_sql} AS SELECT {', '.join([campos, *extras])} FROM {origem}")
        con.unregister("leitura")
        tabelas.append(f"SELECT * FROM {tabela_sql}")
    con.execute(f"CREATE TEMP VIEW {tipo} AS " + " UNION ALL BY NAME ".join(tabelas))


def gravar(con, consulta, destino):
    con.execute(f"COPY ({consulta}) TO {literal(destino)} (FORMAT PARQUET, COMPRESSION ZSTD)")


def gerar_fato(con, destino):
    dimensao = pa.Table.from_pylist([uf._asdict() for uf in UFS])
    con.register("dim_uf", dimensao)
    con.execute((SQL / "ocorrencias.sql").read_text(encoding="utf-8"))
    con.execute("""
        CREATE TEMP TABLE tracados AS
        SELECT DISTINCT tracado_via,
               list_distinct(list_transform(string_split(tracado_via, ';'), lambda x: trim(x))) AS tokens
        FROM (SELECT DISTINCT tracado_via FROM normalizada WHERE tracado_via IS NOT NULL)
    """)
    tokens = registros(con, """
        WITH grupos AS (
            SELECT tracado_via, countif(eh_periodo_bat) AS bat,
                   countif(NOT eh_periodo_bat) AS antigo FROM normalizada GROUP BY 1
        ), itens AS (
            SELECT unnest(tokens) AS token, bat, antigo FROM grupos JOIN tracados USING (tracado_via)
        )
        SELECT token, sum(antigo) AS br_brasil, sum(bat) AS bat
        FROM itens WHERE token <> '' GROUP BY 1 ORDER BY 1
    """)
    flags = {}
    for item in tokens:
        coluna = "tracado_" + normalizar(item["token"])
        if coluna in flags:
            raise ValueError(f"Tokens de traçado ambíguos para {coluna}.")
        item["flag"] = coluna
        flags[coluna] = f"coalesce(list_contains(t.tokens, {literal(item['token'])}), false) AS {coluna}"
    selecao = ["n.* EXCLUDE (_n, _ano_arquivo, _km_original, _lat_anulada, _lon_anulada)",
               "c.eh_ano_completo", *flags.values()]
    gravar(con, f"""
        SELECT {', '.join(selecao)}
        FROM normalizada n JOIN cobertura c USING (ano)
        LEFT JOIN tracados t USING (tracado_via)
        ORDER BY n.data_inversa, n.id
    """, destino)
    con.execute(f"CREATE TEMP VIEW fato AS FROM read_parquet({literal(destino)})")
    return tokens


def auditar(con, pasta, tokens, arquivos):
    if con.execute("""
        SELECT count(*) FROM fato
        WHERE km < 0 OR NOT isfinite(km)
           OR least(mortos, feridos, feridos_leves, feridos_graves) < 0
    """).fetchall()[0][0]:
        raise ValueError("A fato contém km inválido ou contagem negativa de vítimas.")
    con.execute((SQL / "auditoria.sql").read_text(encoding="utf-8"))
    anual = registros(con, "FROM auditoria ORDER BY ano")
    totais = {campo: sum(linha[campo] or 0 for linha in anual) for campo in (
        "lidas", "gravadas", "duplicatas_exatas", "datas_divergentes", "km_nulo", "uf_nula",
        "uf_invalida", "br_nula", "br_zero", "lat_anuladas", "lon_anuladas", "linhas_coord_anulada",
        "divergencias_feridos", "chaves_repetidas", "excesso_ano_id", "excesso_ano_id_final",
    )}
    if (totais["lidas"] != sum(p["total_linhas"] for _, p in arquivos)
            or totais["lidas"] - totais["duplicatas_exatas"] != totais["gravadas"]):
        raise ValueError("Falha na reconciliação entre inventário, deduplicação e Parquet.")
    comparacoes = []
    for linha in anual:
        ano = linha["ano"]
        for i, metrica in enumerate(METRICAS):
            oficial = OFICIAL[ano][i] if ano in OFICIAL else None
            observado = linha[metrica]
            delta = observado - oficial if oficial and observado is not None else None
            pct = 100 * delta / oficial if delta is not None else None
            linha[f"{metrica}_oficial"] = oficial
            linha[f"{metrica}_dif"] = delta
            linha[f"{metrica}_dif_pct"] = pct
            if delta is not None:
                comparacoes.append(dict(ano=ano, metrica=metrica, observado=observado, oficial=oficial,
                                        diferenca=delta, diferenca_absoluta=abs(delta), diferenca_pct=pct))
    con.register("anual", pa.Table.from_pylist(anual))
    gravar(con, "FROM anual ORDER BY ano", pasta / "annual_sanity.parquet")
    contagens = ", ".join(f"count(*) - count({c}) AS {c}" for c in CRITICAS)
    con.execute(f"""
        CREATE TEMP TABLE nulos AS
        WITH totais AS (SELECT ano, count(*) AS linhas, {contagens} FROM fato GROUP BY ano),
        longo AS (UNPIVOT totais ON COLUMNS(* EXCLUDE (ano, linhas)) INTO NAME coluna VALUE nulos)
        SELECT ano, coluna, linhas, nulos, 100.0 * nulos / linhas AS pct_nulos FROM longo
    """)
    gravar(con, "FROM nulos ORDER BY ano, coluna", pasta / "nulls_by_year.parquet")
    amostras = registros(con, """
        SELECT ano, _km_original AS valor, count(*) AS quantidade FROM normalizada
        WHERE km IS NULL GROUP BY 1,2 ORDER BY 1,2
    """)
    ufs = [r[0] for r in con.execute(
        "SELECT DISTINCT uf FROM fato WHERE cod_ibge IS NOT NULL ORDER BY uf").fetchall()]
    # Compare os campos de origem por chave, contando também diferenças entre NULL e valor.
    campos = [c for c in con.table("ocorrencia").columns
              if not c.startswith("_") and c != "id" and c in con.table("fato").columns]
    distintos = ", ".join(f"count(DISTINCT row({c})) AS {c}" for c in campos)
    contagens = ", ".join(f"countif({c} > 1) AS {c}" for c in campos)
    conflitos = registros(con, f"""
        WITH repetidas AS (
            SELECT ano, id FROM fato WHERE id IS NOT NULL GROUP BY ano, id HAVING count(*) > 1
        ), detalhes AS (
            SELECT ano, id, {distintos}
            FROM fato SEMI JOIN repetidas USING (ano, id) GROUP BY ano, id
        )
        SELECT {contagens} FROM detalhes
    """)[0]
    return {
        "totais": totais, "ufs": ufs, "anual": anual, "tokens_tracado_via": tokens,
        "chaves_com_diferenca_por_campo": {c: n for c, n in conflitos.items() if n},
        "km_invalidos": amostras, "anuario": ANUARIO, "comparacoes": comparacoes,
        "tamanho_parquet_bytes": (pasta / "fato_ocorrencias.parquet").stat().st_size,
    }


def fmt(valor):
    if valor is None:
        return "—"
    if isinstance(valor, bool):
        return "Sim" if valor else "Não"
    if isinstance(valor, int):
        return f"{valor:,}".replace(",", ".")
    return str(valor)


def pct(valor):
    return f"{valor:.4f}%".replace(".", ",")


def tabela(titulos, linhas):
    def linha(campos):
        valores = [str(c) if titulo == "Ano" else fmt(c)
                   for titulo, c in zip(titulos, campos, strict=True)]
        return "| " + " | ".join(c.replace("|", r"\|") for c in valores) + " |"

    return "\n".join([linha(titulos), linha(["---"] * len(titulos)), *map(linha, linhas)])


def relatorio(con, resumo, arquivos, opcionais):
    anual, total = resumo["anual"], resumo["totais"]
    tamanho = f"{resumo['tamanho_parquet_bytes'] / 1_000_000:.2f}".replace(".", ",")

    def por_ano(titulos, campos):
        return tabela(titulos.split("|"), ([a[c] for c in campos.split()] for a in anual))

    partes = [
        "# Qualidade dos dados de sinistros da PRF",
        f"Foram lidos **{fmt(total['lidas'])} registros** de {len(arquivos)} CSVs de ocorrências. "
        f"A fato contém **{fmt(total['gravadas'])} linhas** e ocupa {tamanho} MB. "
        f"Duplicatas integrais removidas — {fmt(total['duplicatas_exatas'])}.",
        "## Cobertura e reconciliação",
        "Lidas, removidas e datas divergentes usam o ano do arquivo. Gravadas e os demais indicadores "
        "usam o ano de data_inversa. A cobertura é considerada completa se incluir 1º de janeiro e "
        "31 de dezembro. Essa regra não garante a ausência de lacunas intermediárias. "
        "Exclua períodos parciais de rankings e comparações anuais de anos fechados.",
        por_ano("Ano|Lidas|Removidas|Gravadas|Datas divergentes|Mínimo|Máximo|Completo|UFs",
                "ano lidas duplicatas_exatas gravadas datas_divergentes data_min data_max eh_ano_completo ufs"),
        f"UFs identificadas ({len(resumo['ufs'])}/27) — " + ", ".join(resumo["ufs"]) + ". "
        "A junção à esquerda com src/geo_dim.py preserva registros sem correspondência.",
        f"**Alerta de UF** — {fmt(total['uf_nula'])} nulas e {fmt(total['uf_invalida'])} "
        "siglas fora da dimensão.",
        "## Conferência com o Anuário Estatístico PRF 2025",
        f"[Série histórica nacional, página 13]({ANUARIO}). A diferença em unidades é o valor "
        "observado menos o oficial. O percentual usa o oficial como denominador. "
        "Nenhuma contagem foi ajustada para coincidir com o Anuário.",
        tabela(["Ano", "Indicador", "Parquet", "PRF", "Diferença", "Dif. absoluta", "Dif. %"],
               ([r["ano"], r["metrica"], r["observado"], r["oficial"], r["diferenca"],
                 r["diferenca_absoluta"], pct(r["diferenca_pct"])] for r in resumo["comparacoes"])),
        "## Duplicatas e consistência",
        "A deduplicação compara todos os campos brutos de cada arquivo antes das conversões. "
        "A chave ano + id é auditada antes e depois. Excesso conta as linhas além da primeira "
        "por chave com id preenchido. Registros distintos permanecem na fato. A coluna de "
        "divergências compara feridos com a soma de leves e graves sem modificar os valores.",
        por_ano("Ano|Chaves repetidas|Excesso antes|Excesso depois|Divergências de feridos",
                "ano chaves_repetidas excesso_ano_id excesso_ano_id_final divergencias_feridos"),
        f"Após a deduplicação, há **{total['excesso_ano_id_final']} linhas excedentes por ano + id**. "
        "A tabela indica em quantas chaves cada campo original normalizado varia. Uma chave pode "
        "aparecer em mais de um campo. Considere o risco de contar vítimas mais de uma vez "
        "antes de agregar ou juntar essas linhas.",
        tabela(["Campo", "Chaves com valores distintos"], resumo["chaves_com_diferenca_por_campo"].items()),
        "## Rodovias e coordenadas",
        f"BR permanece textual, com {fmt(total['br_nula'])} nulos e {fmt(total['br_zero'])} "
        "valores iguais a 0 preservados. O km é DOUBLE. Valores negativos, não finitos ou ilegíveis ficam "
        "como NULL. A tabela mostra os valores originais agrupados.",
        tabela(["Ano", "km original", "Quantidade"],
               ([r["ano"], r["valor"], r["quantidade"]] for r in resumo["km_invalidos"])),
        "Latitude e longitude são anuladas separadamente fora dos intervalos de −90 a 90 e "
        "−180 a 180 ou quando não numéricas. Ausências originais não contam como anulações. "
        "Linhas afetadas contam a união dos dois erros. O retângulo de −35 a 6 e −75 a −33 "
        "é uma aproximação geográfica, sem teste de fronteira. Até 2016 não há coordenadas.",
        por_ano("Ano|km nulo|BR nula|BR 0|UF nula|UF inválida|Lat. anulada|Lon. anulada|Linhas afetadas|Pares no retângulo",
                "ano km_nulo br_nula br_zero uf_nula uf_invalida lat_anuladas lon_anuladas linhas_coord_anulada coordenadas_br"),
    ]
    for a in anual:
        if a["ano"] == 2017:
            partes.append(f"**2017** teve {a['lat_anuladas']} latitudes e {a['lon_anuladas']} "
                          f"longitudes anuladas em {a['linhas_coord_anulada']} linhas.")
    partes.extend([
        "## Nulos por coluna crítica e ano",
        "Percentuais calculados sobre as linhas gravadas. Os 100% de ausência nos cinco campos "
        "introduzidos pelo BAT são estruturais até 2016.",
    ])
    nulos = {(ano, c): pct(v) for ano, c, v in con.execute("SELECT ano, coluna, pct_nulos FROM nulos").fetchall()}
    for i in range(0, len(CRITICAS), 6):
        campos = CRITICAS[i:i+6]
        partes.append(tabela(["Ano", *campos], (
            [a["ano"], *(nulos.get((a["ano"], c)) for c in campos)] for a in anual
        )))
    partes.extend([
        "## Atributos do traçado",
        "A string original é preservada. Cada atributo separado por ponto e vírgula gera uma "
        "flag por correspondência exata após aparar espaços. Uma ocorrência pode ter várias flags. "
        "Ausência de traçado produz flags falsas.",
        tabela(["Token", "Flag", "BR-Brasil", "BAT"],
               ([t["token"], t["flag"], t["br_brasil"], t["bat"]] for t in resumo["tokens_tracado_via"])),
        "## Transformações e limites históricos",
        "O ETL confere o cabeçalho e o total de registros com reports/raw_schema_inventory.json. "
        "Os nomes passam a snake_case sem acentos. A grafia condicao_metereologica observada "
        "nos arquivos é corrigida para condicao_meteorologica. A forma acentuada condição_meteorologica "
        "também converge para esse nome.",
        "O ano original, presente até 2015, é ignorado na derivação. Data e dia da semana vêm "
        "de data_inversa, hora vem de horario e ano_mes segue AAAA-MM. As datas e o separador "
        "decimal de km seguem o perfil individual de cada CSV.",
        tabela(["Arquivo", "Encoding", "Delimitador", "Formato de data", "Decimal de km"],
               ([p.name, f["encoding"], f["separador"], f["data_inversa"]["formatos"][0],
                 " ".join(f["separador_decimal_km"])] for p, f in arquivos)),
        "Campos vazios, (null), null e NA são tratados como ausências nas dimensões descritivas. "
        "Causa e tipo recebem apenas remoção de espaços externos. Em uso_solo, Sim vira Urbano "
        "e Não vira Rural no BAT. Latitude, longitude, regional, delegacia e uop surgem em 2017.",
        "O e-DAT em 2015 afeta a cobertura dos sinistros sem vítimas. A mudança de BR-Brasil "
        "para BAT em 2017 separa as taxonomias. Não compare causas e tipos como categorias "
        "equivalentes entre os dois períodos.",
        "## Bases complementares",
        ", ".join(opcionais) if opcionais else "Nenhum CSV de pessoas ou de todas as causas e tipos foi encontrado.",
    ])
    return "\n\n".join(partes) + "\n"


def imprimir(resumo):
    t = resumo["totais"]
    print("\nAno     Lidas  Gravadas  Data mínima  Data máxima  Completo")
    for a in resumo["anual"]:
        print(f"{a['ano']} {fmt(a['lidas']):>8} {fmt(a['gravadas']):>9}  "
              f"{fmt(a['data_min']):>11}  {fmt(a['data_max']):>11}  {fmt(a['eh_ano_completo'])}")
        if a["ano"] == 2017:
            print(f"     Anuladas em 2017: {a['lat_anuladas']} latitudes, {a['lon_anuladas']} "
                  f"longitudes em {a['linhas_coord_anulada']} linhas.")
    print(f"\n{fmt(t['lidas'])} lidas | {fmt(t['gravadas'])} gravadas | "
          f"{t['duplicatas_exatas']} duplicatas exatas removidas | "
          f"{t['excesso_ano_id_final']} linhas excedentes por ano + id após deduplicação")
    print(f"Datas divergentes: {t['datas_divergentes']} | km nulo: {t['km_nulo']} | "
          f"BR nula/zero: {t['br_nula']}/{t['br_zero']} | divergências de feridos: {t['divergencias_feridos']}")
    if t["uf_nula"] or t["uf_invalida"]:
        print(f"ALERTA: {t['uf_nula']} UFs nulas e {t['uf_invalida']} inválidas. Linhas mantidas.")
    print("\nAno  Indicador        Parquet   Anuário  Diferença   Dif. %")
    for c in resumo["comparacoes"]:
        print(f"{c['ano']} {c['metrica']:<15} {fmt(c['observado']):>8} {fmt(c['oficial']):>9} "
              f"{fmt(c['diferenca']):>10} {pct(c['diferenca_pct']):>10}")
    print(f"\nfato_ocorrencias.parquet: {resumo['tamanho_parquet_bytes']/1_000_000:.2f} MB")


def executar(raiz=ROOT):
    grupos = fontes(raiz)
    processados, artefatos = raiz / "data/processed", raiz / "data/artifacts"
    processados.mkdir(parents=True, exist_ok=True)
    artefatos.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=processados, prefix="etl-") as tmp:
        pasta = Path(tmp)
        with duckdb.connect(config={"threads": 4}) as con:
            con.execute(f"SET temp_directory = {literal(pasta / 'spill')}")
            con.execute("SET preserve_insertion_order = false")
            carregar(con, "ocorrencia", grupos["ocorrencia"])
            tokens = gerar_fato(con, pasta / "fato_ocorrencias.parquet")
            resumo = auditar(con, pasta, tokens, grupos["ocorrencia"])
            opcionais = []
            for tipo, nome in (("pessoa", "fato_pessoas.parquet"), ("causas_tipos", "bridge_causas_tipos.parquet")):
                if tipo not in grupos:
                    continue
                carregar(con, tipo, grupos[tipo])
                campos = con.table(tipo).columns
                ano = ", year(data_inversa)::INTEGER AS ano" if "data_inversa" in campos else ""
                gravar(con, f"SELECT *{ano} FROM {tipo}", pasta / nome)
                opcionais.append(nome)
            texto = relatorio(con, resumo, grupos["ocorrencia"], opcionais)
        (pasta / "data_quality_report.md").write_text(texto, encoding="utf-8")
        (pasta / "quality_summary.json").write_text(
            json.dumps(resumo, ensure_ascii=False, indent=2, default=str, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        for nome in ("fato_ocorrencias.parquet", *opcionais):
            (pasta / nome).replace(processados / nome)
        for nome in ("quality_summary.json", "annual_sanity.parquet", "nulls_by_year.parquet"):
            (pasta / nome).replace(artefatos / nome)
        (pasta / "data_quality_report.md").replace(raiz / "reports/data_quality_report.md")
    imprimir(resumo)
    return resumo


if __name__ == "__main__":
    executar()
