"""Fase 2. Gera exclusivamente agregados e resultados estatísticos para publicação."""

import json
import tempfile
from pathlib import Path

import duckdb

if __package__:
    from . import stats_models
    from .geo_dim import UFS
else:
    import stats_models
    from geo_dim import UFS


ROOT = Path(__file__).resolve().parents[1]
PROCESSADOS = ROOT / "data/processed"
ARTEFATOS = ROOT / "data/artifacts"
CONSULTAS = (
    "01_serie_historica.sql", "02_hotspots_trechos.sql", "03_perfil_temporal.sql",
    "04_pista_infraestrutura.sql", "05_pessoas_e_causas.sql",
)
ORDENS = {
    "serie_anual_nacional": "ano",
    "uf_resumo_anual": "ano, regiao, uf, tipo_pista",
    "serie_mensal_uf": "ano_mes, regiao, uf",
    "hotspots_10km": "regiao, uf, br, faixa_km",
    "hotspots_20km": "regiao, uf, br, faixa_km",
    "matriz_hora_dia_uf": "regiao, uf, tipo_pista, hora, dia_semana",
    "perfil_fatores_uf": "regiao, uf, tipo_pista, uso_solo, fase_dia, condicao_meteorologica, tipo_acidente",
    "causas_top_bat_uf": "regiao, uf, tipo_pista, causa_acidente",
}
SAIDAS = [f"{nome}.parquet" for nome in ORDENS] + [
    "stats_chi2.parquet", "stats_logit_or.csv", "stats_meta.json", "metrics_summary.json"
]


def registros(con, comando):
    resultado = con.execute(comando)
    nomes = [c[0] for c in resultado.description]
    return [dict(zip(nomes, linha)) for linha in resultado.fetchall()]


def preparar(con):
    con.read_parquet(str(PROCESSADOS / "fato_ocorrencias.parquet")).create_view("fato")
    for tabela in ("fato_pessoas", "bridge_causas_tipos"):
        arquivo = PROCESSADOS / f"{tabela}.parquet"
        if arquivo.exists():
            con.read_parquet(str(arquivo)).create_view(tabela)
    for arquivo in CONSULTAS:
        con.execute((ROOT / "sql" / arquivo).read_text(encoding="utf-8"))


def exportar(con, pasta):
    for nome, ordem in ORDENS.items():
        arquivo = pasta / f"{nome}.parquet"
        con.execute(f"COPY (SELECT * FROM {nome} ORDER BY {ordem}) TO ? "
                    "(FORMAT PARQUET, COMPRESSION ZSTD)", [str(arquivo)])


def validar(con, pasta, nacional):
    # Validar os arquivos efetivamente gravados e a compatibilidade com a chave do mapa.
    for nome in ORDENS:
        con.read_parquet(str(pasta / f"{nome}.parquet")).create_view(f"saida_{nome}")
    malha = json.loads((ARTEFATOS / "br_ufs.geojson").read_bytes())
    mapa = {str(f["properties"]["codarea"]) for f in malha["features"]}
    pares = set(con.execute("SELECT DISTINCT uf, cod_ibge FROM saida_uf_resumo_anual").fetchall())
    if (pares != {(u.uf, u.cod_ibge) for u in UFS} or len(pares) != 27
            or {cod for _, cod in pares} != mapa or len(malha["features"]) != 27):
        raise ValueError("UFs incompatíveis com a dimensão geográfica ou com a malha.")
    totais = {nome: con.execute(f"SELECT sum(ocorrencias) FROM saida_{nome}").fetchall()[0][0]
              for nome in ORDENS}
    sem_uf = nacional["ocorrencias"] - nacional["uf_nula"]
    bat, bat_uf = con.execute("SELECT count(*), count(uf) FROM bat_fechado").fetchall()[0]
    esperados = {
        "serie_anual_nacional": nacional["ocorrencias"], "uf_resumo_anual": sem_uf,
        "serie_mensal_uf": sem_uf, "matriz_hora_dia_uf": bat_uf, "perfil_fatores_uf": bat,
        "causas_top_bat_uf": bat,
    }
    for nome, esperado in esperados.items():
        if totais[nome] != esperado:
            raise ValueError(f"{nome}: a soma de ocorrências divergiu da base de entrada.")
    for km, corte in ((10, 20), (20, 30)):
        erros = con.execute(f"""
            SELECT count(*) FROM saida_hotspots_{km}km
            WHERE ocorrencias < 5 OR atende_corte_minimo <> (ocorrencias >= {corte})
               OR (rank_brasil IS NOT NULL) <> atende_corte_minimo
               OR (rank_uf IS NOT NULL) <> atende_corte_minimo
               OR (lat_mediana IS NULL) <> (ocorrencias_com_coord = 0)
               OR (lon_mediana IS NULL) <> (ocorrencias_com_coord = 0)
        """).fetchall()[0][0]
        if erros:
            raise ValueError(f"{erros} trechos de {km} km inconsistentes.")
    return {"ufs": len(pares), "somas_ocorrencias": totais}


def comparar_ytd(con):
    linhas = registros(con, "FROM comparativo_ytd ORDER BY ano")
    if not linhas:
        return None
    if len(linhas) != 2:
        raise ValueError("Comparação parcial sem o ano imediatamente anterior.")
    antes, atual = linhas
    metricas = {}
    for coluna in antes:
        if coluna.endswith("_ytd"):
            a, b = antes[coluna], atual[coluna]
            metricas[coluna[:-4]] = {
                "anterior": a, "atual": b, "diferenca": b - a,
                "variacao_pct": (b - a) * 100 / a if a else None,
            }
    return {"ano_anterior": antes["ano"], "ano_atual": atual["ano"],
            "mes_inicio": 1, "mes_fim": atual["mes_fim"], "metricas": metricas}


def numero(n, casas=0):
    return f"{n:,.{casas}f}".translate(str.maketrans(".,", ",."))


def achados(con, ytd, meta, estimativas):
    anos = f"{min(meta['anos'])}–{max(meta['anos'])}"
    ultimo = registros(con, "FROM nacional WHERE eh_ano_completo ORDER BY ano DESC LIMIT 1")[0]
    trecho = registros(con, """
        SELECT * FROM hotspots_10km WHERE rank_brasil = 1 ORDER BY uf, br, faixa_km LIMIT 1
    """)[0]
    pista = estimativas.loc[estimativas["termo"] == "tipo_pista[Simples]"].iloc[0]
    frases = [
        f"Em {ultimo['ano']}, a PRF registrou {numero(ultimo['ocorrencias'])} sinistros e "
        f"{numero(ultimo['mortos'])} mortes nas rodovias federais.",
        f"Em {anos}, {numero(meta['eventos'])} dos {numero(meta['n_efetivo'])} sinistros analisados "
        f"({numero(100 * meta['eventos'] / meta['n_efetivo'], 2)}%) tiveram morte ou ferimento grave.",
        f"Em {anos}, a BR-{trecho['br'].zfill(3)} em {trecho['uf']}, do km {trecho['faixa_km']:.0f} "
        f"até antes do km {trecho['faixa_km'] + 10:.0f}, atingiu o maior índice ponderado por 100 "
        f"ocorrências ({numero(trecho['indice_ponderado_100'], 1)}) entre trechos de 10 km com "
        f"ao menos 20 registros. O trecho teve {trecho['ocorrencias']} sinistros e {trecho['mortos']} mortes.",
        f"Entre os sinistros de {anos}, a razão de chances ajustada de desfecho grave ou fatal "
        f"em pista simples frente à dupla foi {numero(pista.odds_ratio, 2)} "
        f"(IC 95% de {numero(pista.ic95_inf, 2)} a {numero(pista.ic95_sup, 2)}).",
    ]
    if ytd:
        m = ytd["metricas"]
        fim = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()[ytd["mes_fim"]-1]
        frases.insert(1, f"De janeiro a {fim}, os sinistros passaram de {numero(m['ocorrencias']['anterior'])} "
                      f"em {ytd['ano_anterior']} para {numero(m['ocorrencias']['atual'])} em {ytd['ano_atual']} "
                      f"({numero(m['ocorrencias']['variacao_pct'], 2)}% de variação). As mortes passaram "
                      f"de {numero(m['mortos']['anterior'])} para {numero(m['mortos']['atual'])}.")
    else:
        frases.append(f"No período {anos}, 27 UFs integram o recorte nacional do BAT.")
    return frases


def resumir(con, pasta, meta, estimativas):
    nacional = registros(con, "FROM cobertura_nacional")[0]
    verificacoes = validar(con, pasta, nacional)
    repetidas = registros(con, "FROM repetidas_anuais ORDER BY ano")
    trechos = registros(con, "FROM auditoria_trechos")[0]
    trechos["por_escala"] = registros(con, """
        SELECT largura_km, count(*) AS trechos_publicados, countif(atende_corte_minimo) AS ranqueados,
               countif(ocorrencias_com_coord = 0) AS trechos_sem_ponto,
               sum(ocorrencias) AS ocorrencias_publicadas,
               sum(ocorrencias - ocorrencias_com_coord) AS sem_coord_nos_trechos_publicados,
               sum(ocorrencias - ocorrencias_com_coord) FILTER (WHERE atende_corte_minimo)
                   AS sem_coord_nos_trechos_ranqueados
        FROM trechos GROUP BY largura_km ORDER BY largura_km
    """)
    for escala in trechos["por_escala"]:
        escala["ocorrencias_abaixo_5"] = trechos["elegiveis_trechos"] - escala["ocorrencias_publicadas"]
    trechos["metodo"] = (
        "BAT, anos completos. Trechos [km inicial, km inicial + largura). "
        "Índice analítico de 13 pontos por morte, 5 por ferido grave e 1 por ferido leve. "
        "Ranking denso decrescente do índice por 100 ocorrências. Mínimos de 20 para 10 km e 30 para 20 km. "
        "Abaixo de cinco ocorrências o trecho não é publicado. Medianas só usam pares válidos. "
        "Sem VMD, os rankings não medem risco por veículo."
    )
    ytd = comparar_ytd(con)
    return {
        "totais_nacionais": nacional, "validacao": verificacoes,
        "nulos_uf_br_km": {"mesmas_linhas": nacional["algum_nulo"] == nacional["tres_nulos"],
                            "ids_por_ano": registros(con, "FROM nulos_anuais ORDER BY ano")},
        "chaves_repetidas": {
            "chaves": sum(a["chaves"] for a in repetidas), "linhas": sum(a["linhas"] for a in repetidas),
            "por_ano": repetidas,
            "ressalva": "Os registros diferem em atributos e foram preservados. Em v2/v3, ano + id não "
                        "garante unicidade. Auditar chaves e granularidade antes de JOINs com pessoas ou causas. "
                        "Nunca somar vítimas ou ocorrências a partir da ponte.",
        },
        "bases_opcionais": registros(con, "FROM bases_opcionais")[0],
        "hotspots": trechos, "comparativo_ytd": ytd,
        "achados_readme": achados(con, ytd, meta, estimativas),
        "notas": [
            "A série nacional inclui UFs nulas. As séries por UF exigem UF preenchida.",
            "Letalidade é o número de mortos por 100 ocorrências. Severidade soma mortos e feridos graves por 100 ocorrências.",
            "YoY e média móvel usam ocorrências de anos fechados consecutivos. YTD compara os mesmos meses.",
            "O e-DAT em 2015 altera a cobertura de sinistros sem vítimas. A transição BR-Brasil/BAT em 2017 "
            "impede a unificação de categorias de causa ou tipo. A série exibe as quebras para contextualizar variações.",
            "As causas do BAT usam somente a causa principal da fato. Os resultados estatísticos expressam associações.",
        ],
    }


def imprimir(resumo, chi, estimativas, meta):
    t = resumo["totais_nacionais"]
    print(f"Soma nacional: {numero(resumo['validacao']['somas_ocorrencias']['serie_anual_nacional'])}"
          f" | UFs: {resumo['validacao']['ufs']} | Última data: {t['data_max']}")
    print(f"UF, BR e km nulos nas mesmas linhas: {resumo['nulos_uf_br_km']['mesmas_linhas']}")
    for r in resumo["nulos_uf_br_km"]["ids_por_ano"]:
        print(f"  {r['ano']} ({r['quantidade']}) — {', '.join(r['ids'])}")
    d = resumo["chaves_repetidas"]
    print(f"Chaves repetidas: {d['chaves']} ({d['linhas']} linhas)")
    print(" | ".join(f"{r['ano']} {r['taxonomia_causa']}: {r['chaves']}" for r in d["por_ano"]))
    h = resumo["hotspots"]
    print(f"BR zero na série: {t['br_zero']} | BAT fechado: {h['bat_anos_completos']} | "
          f"BR inválida: {h['br_invalida']} | Elegíveis: {h['elegiveis_trechos']}")
    print(f"Sem coordenadas válidas: {h['sem_coord_antes_filtros']} antes dos filtros, "
          f"{h['excluidas_mediana_mapa']} excluídas das medianas, "
          f"{h['coordenadas_nulas_2017']} com coordenada nula em 2017.")
    ytd = resumo["comparativo_ytd"]
    if ytd:
        print(f"\nYTD meses 1–{ytd['mes_fim']}  {ytd['ano_anterior']} → {ytd['ano_atual']}")
        for k, v in ytd["metricas"].items():
            print(f"  {k:<19} {numero(v['anterior']):>8} → {numero(v['atual']):>8} "
                  f"({numero(v['variacao_pct'], 2)}%)")
    print("\nQui-quadrado de Pearson e V de Cramér")
    for r in chi:
        p = f"= {r['p_valor']:.3g}" if r["p_valor"] else "< 1e-300"
        print(f"  {r['variavel']:<25} N={r['n']}  chi2={r['chi2']:.2f} gl={r['gl']} "
              f"V={r['v_cramer']:.4f} p {p}")
    print(f"\nLogit N={meta['n_efetivo']} | descartados={meta['descartados_nulos']} | "
          f"pseudo-R² de McFadden={meta['pseudo_r2_mcfadden']:.5f} | VIF máximo="
          f"{meta['diagnosticos']['vif_maximo']:.2f} | convergiu sem separação")
    for r in estimativas.query("termo != 'const'").nlargest(5, "odds_ratio").itertuples():
        print(f"  {r.termo} vs. {r.referencia}: OR {r.odds_ratio:.3f} "
              f"(IC 95% {r.ic95_inf:.3f}–{r.ic95_sup:.3f})")
    print("\nAchados para o README")
    for i, frase in enumerate(resumo["achados_readme"], 1):
        print(f"{i}. {frase}")
    print("Associações sem inferência causal. Não há denominador de exposição ao tráfego.")
    tamanho = 0
    print("\nArquivos de data/artifacts/")
    for arquivo in sorted(ARTEFATOS.rglob("*")):
        if arquivo.is_file():
            n = arquivo.stat().st_size
            tamanho += n
            print(f"  {arquivo.name:<35} {numero(n):>12} bytes")
    print(f"Total: {numero(tamanho / 1_000_000, 3)} MB")


def executar():
    # Só os nomes da lista da Fase 2 podem ser publicados. A Fase 1 fica intacta.
    with tempfile.TemporaryDirectory(dir=PROCESSADOS, prefix="fase2-") as temporario:
        pasta = Path(temporario)
        with duckdb.connect(config={"threads": 4}) as con:
            preparar(con)
            exportar(con, pasta)
            chi, estimativas, meta = stats_models.executar(con, pasta)
            resumo = resumir(con, pasta, meta, estimativas)
        (pasta / "metrics_summary.json").write_text(
            json.dumps(resumo, ensure_ascii=False, indent=2, allow_nan=False, default=str) + "\n",
            encoding="utf-8",
        )
        for nome in SAIDAS:
            (pasta / nome).replace(ARTEFATOS / nome)
    imprimir(resumo, chi, estimativas, meta)


if __name__ == "__main__":
    executar()
