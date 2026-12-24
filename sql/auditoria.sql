-- No CSV as contagens são por ano do arquivo. Na fato o ano vem da data.
CREATE TEMP TABLE auditoria AS
WITH origens AS (
    SELECT _ano_arquivo AS ano, sum(_n)::BIGINT AS lidas,
           sum(_n - 1)::BIGINT AS duplicatas_exatas,
           sum(_n) FILTER (WHERE ano IS DISTINCT FROM _ano_arquivo) AS datas_divergentes
    FROM normalizada GROUP BY _ano_arquivo
), chaves AS (
    SELECT ano, id, sum(_n) AS antes, count(*) AS depois
    FROM normalizada WHERE id IS NOT NULL GROUP BY ano, id
), repetidas AS (
    SELECT ano, countif(antes > 1) AS chaves_repetidas,
           sum(antes - 1)::BIGINT AS excesso_ano_id,
           sum(depois - 1)::BIGINT AS excesso_ano_id_final
    FROM chaves GROUP BY ano
), ajustes AS (
    SELECT ano, countif(_lat_anulada) AS lat_anuladas, countif(_lon_anulada) AS lon_anuladas,
           countif(_lat_anulada OR _lon_anulada) AS linhas_coord_anulada
    FROM normalizada GROUP BY ano
), parquet AS (
    SELECT ano, count(*) AS gravadas, count(*) AS sinistros,
           sum(feridos_leves)::BIGINT AS feridos_leves, sum(feridos_graves)::BIGINT AS feridos_graves,
           sum(mortos)::BIGINT AS mortos, countif(km IS NULL) AS km_nulo,
           countif(br IS NULL) AS br_nula, countif(br = '0') AS br_zero,
           countif(uf IS NULL) AS uf_nula, countif(uf IS NOT NULL AND cod_ibge IS NULL) AS uf_invalida,
           count(DISTINCT cod_ibge) AS ufs,
           countif(feridos <> feridos_leves + feridos_graves) AS divergencias_feridos,
           countif(coord_valida_br) AS coordenadas_br
    FROM fato GROUP BY ano
)
SELECT ano, coalesce(lidas, 0) AS lidas, coalesce(gravadas, 0) AS gravadas,
       coalesce(duplicatas_exatas, 0) AS duplicatas_exatas,
       coalesce(datas_divergentes, 0)::BIGINT AS datas_divergentes,
       c.* EXCLUDE (ano), r.* EXCLUDE (ano), a.* EXCLUDE (ano), p.* EXCLUDE (ano, gravadas)
FROM origens FULL JOIN parquet p USING (ano)
LEFT JOIN cobertura c USING (ano)
LEFT JOIN repetidas r USING (ano)
LEFT JOIN ajustes a USING (ano)
ORDER BY ano;
