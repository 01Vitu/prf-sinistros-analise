-- Entrada comum: a view fato lê somente o Parquet de ocorrências.
-- As quebras de 2015 (e-DAT) e 2017 (BR-Brasil para BAT) afetam comparações.
-- Não combinar as categorias de causa ou tipo entre as duas taxonomias.
CREATE TEMP VIEW bat_fechado AS
SELECT * FROM fato WHERE ano >= 2017 AND eh_ano_completo;

-- Sem filtro de UF no nacional, inclusive nas janelas de comparação.
CREATE TEMP TABLE nacional AS
SELECT ano, eh_ano_completo, taxonomia_causa, min(data_inversa) AS data_min,
       max(data_inversa) AS data_max, count(*) AS ocorrencias, countif(com_vitima) AS com_vitima,
       sum(mortos)::BIGINT AS mortos, sum(feridos_graves)::BIGINT AS feridos_graves,
       sum(feridos_leves)::BIGINT AS feridos_leves
FROM fato GROUP BY ALL;

-- Último mês completo do ano mais recente, se parcial. Neste lote é novembro.
CREATE TEMP VIEW janela_ytd AS
SELECT ano AS ano_parcial, month(data_max) - (data_max <> last_day(data_max))::INT AS mes_fim
FROM nacional WHERE NOT eh_ano_completo AND ano = (SELECT max(ano) FROM nacional);

CREATE TEMP TABLE comparativo_ytd AS
SELECT ano, mes_fim, count(*) AS ocorrencias_ytd, countif(com_vitima) AS com_vitima_ytd,
       sum(mortos)::BIGINT AS mortos_ytd, sum(feridos_graves)::BIGINT AS feridos_graves_ytd,
       sum(feridos_leves)::BIGINT AS feridos_leves_ytd
FROM fato CROSS JOIN janela_ytd
WHERE ano BETWEEN ano_parcial-1 AND ano_parcial AND mes <= mes_fim
GROUP BY ALL;

-- YoY e média móvel de ocorrências só usam anos consecutivos fechados.
-- Não preencher médias com janelas de um ou dois anos.
CREATE TEMP TABLE serie_anual_nacional AS
WITH janelas AS (
    SELECT ano,
           CASE WHEN ano - lag(ano) OVER w = 1
                THEN 100.0 * (ocorrencias / nullif(lag(ocorrencias) OVER w, 0) - 1) END AS variacao_yoy_pct,
           CASE WHEN ano - lag(ano, 2) OVER w = 2
                THEN avg(ocorrencias) OVER (ORDER BY ano ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
           END AS media_movel_3_anos
    FROM nacional WHERE eh_ano_completo WINDOW w AS (ORDER BY ano)
)
SELECT n.*, n.ano IN (2015, 2017) AS quebra_serie,
       100.0 * n.mortos / n.ocorrencias AS letalidade,
       100.0 * n.mortos / nullif(n.com_vitima, 0) AS mortos_por_100_com_vitima,
       j.variacao_yoy_pct, j.media_movel_3_anos, y.* EXCLUDE (ano),
       100.0 * (y.ocorrencias_ytd / nullif(lag(y.ocorrencias_ytd) OVER (ORDER BY n.ano), 0) - 1)
           AS variacao_ytd_pct
FROM nacional n LEFT JOIN janelas j USING (ano) LEFT JOIN comparativo_ytd y USING (ano);

-- As séries geográficas não distribuem os registros sem UF por imputação.
CREATE TEMP TABLE uf_resumo_anual AS
WITH grupos AS (
    SELECT ano, regiao, uf, cod_ibge, tipo_pista, eh_ano_completo,
           count(*) AS ocorrencias, countif(com_vitima) AS com_vitima,
           sum(mortos)::BIGINT AS mortos, sum(feridos_graves)::BIGINT AS feridos_graves,
           sum(feridos_leves)::BIGINT AS feridos_leves
    FROM fato WHERE uf IS NOT NULL GROUP BY ALL
)
SELECT *, 100.0 * mortos / ocorrencias AS letalidade,
       100.0 * mortos / nullif(com_vitima, 0) AS mortos_por_100_com_vitima,
       CASE WHEN eh_ano_completo AND lag(eh_ano_completo) OVER w AND ano - lag(ano) OVER w = 1
            THEN 100.0 * (ocorrencias / nullif(lag(ocorrencias) OVER w, 0) - 1) END AS variacao_yoy_pct,
       CASE WHEN bool_and(eh_ano_completo) OVER w3 AND ano - lag(ano, 2) OVER w = 2
            THEN avg(ocorrencias) OVER w3 END AS media_movel_3_anos
FROM grupos WINDOW w AS (PARTITION BY regiao, uf, cod_ibge, tipo_pista ORDER BY ano),
                  w3 AS (w ROWS BETWEEN 2 PRECEDING AND CURRENT ROW);

CREATE TEMP TABLE serie_mensal_uf AS
SELECT ano_mes, ano, mes, regiao, uf, eh_ano_completo, count(*) AS ocorrencias,
       sum(mortos)::BIGINT AS mortos, countif(com_vitima) AS com_vitima
FROM fato WHERE uf IS NOT NULL GROUP BY ALL;

-- Auditoria de cobertura. A união e a interseção contam as mesmas linhas
-- somente quando a ausência dos três campos é simultânea em todos os casos.
CREATE TEMP VIEW cobertura_nacional AS
SELECT min(data_inversa) AS data_min, max(data_inversa) AS data_max,
       count(*) AS ocorrencias, countif(com_vitima) AS com_vitima,
       countif(eh_grave_ou_fatal) AS grave_ou_fatal, sum(mortos) AS mortos,
       sum(feridos_graves) AS feridos_graves, sum(feridos_leves) AS feridos_leves,
       countif(uf IS NULL) AS uf_nula, countif(br IS NULL) AS br_nula,
       countif(km IS NULL) AS km_nulo, countif(br = '0') AS br_zero,
       countif(uf IS NULL OR br IS NULL OR km IS NULL) AS algum_nulo,
       countif(uf IS NULL AND br IS NULL AND km IS NULL) AS tres_nulos
FROM fato;

-- A lista anual traz só os identificadores de auditoria, sem copiar registros da fato.
CREATE TEMP VIEW nulos_anuais AS
SELECT ano, count(*) AS quantidade, list(id ORDER BY id) AS ids
FROM fato WHERE uf IS NULL AND br IS NULL AND km IS NULL GROUP BY ano;

CREATE TEMP VIEW repetidas_anuais AS
WITH repetidas AS (
    SELECT ano, taxonomia_causa, id, count(*) AS n FROM fato
    WHERE id IS NOT NULL GROUP BY ALL HAVING count(*) > 1
)
SELECT ano, taxonomia_causa, count(*) AS chaves, sum(n) AS linhas
FROM repetidas GROUP BY ALL;
