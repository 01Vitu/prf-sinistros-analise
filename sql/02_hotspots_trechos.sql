-- Um registro sem coordenada pode compor o trecho identificado por UF, BR e km.
-- A exclusão geográfica só vale para medianas e pontos no mapa.
CREATE TEMP VIEW candidatos AS
SELECT *, coalesce(trim(br), '') NOT IN ('', '0', '000') AS br_valida
FROM bat_fechado;

CREATE TEMP VIEW base_trechos AS
SELECT * FROM candidatos WHERE uf IS NOT NULL AND br_valida AND km IS NOT NULL;

CREATE TEMP TABLE auditoria_trechos AS
SELECT count(*) AS bat_anos_completos,
       countif(uf IS NULL) AS sem_uf, countif(NOT br_valida) AS br_invalida,
       countif(br IS NULL) AS br_nula, countif(trim(br) = '0') AS br_zero,
       countif(uf IS NOT NULL AND NOT br_valida) AS excluidas_br_apos_uf,
       countif(uf IS NOT NULL AND br_valida AND km IS NULL) AS excluidas_km_apos_br,
       countif(uf IS NOT NULL AND br_valida AND km IS NOT NULL) AS elegiveis_trechos,
       countif(NOT coord_valida_br) AS sem_coord_antes_filtros,
       countif(NOT coord_valida_br AND NOT br_valida) AS sem_coord_e_br_invalida,
       countif(ano = 2017 AND (latitude IS NULL OR longitude IS NULL)) AS coordenadas_nulas_2017,
       countif(uf IS NOT NULL AND br_valida AND km IS NOT NULL AND NOT coord_valida_br)
           AS excluidas_mediana_mapa
FROM candidatos;

-- Cada escala tem seu próprio universo. Nunca somar as duas escalas juntas.
-- A moda desempata pelo nome da categoria em ordem alfabética.
CREATE TEMP TABLE trechos AS
WITH escalas AS (
    SELECT b.*, largura_km, CASE largura_km WHEN 10 THEN faixa_km_10 ELSE faixa_km_20 END AS faixa_km
    FROM base_trechos b CROSS JOIN (VALUES (10), (20)) AS escala(largura_km)
), grupos AS (
    SELECT largura_km, regiao, uf, br, faixa_km,
           mode(tipo_pista ORDER BY tipo_pista) AS tipo_pista_predominante,
           median(latitude) FILTER (WHERE coord_valida_br) AS lat_mediana,
           median(longitude) FILTER (WHERE coord_valida_br) AS lon_mediana,
           countif(coord_valida_br) AS ocorrencias_com_coord,
           count(*) AS ocorrencias, countif(com_vitima) AS com_vitima,
           sum(mortos)::BIGINT AS mortos, sum(feridos_graves)::BIGINT AS feridos_graves,
           sum(feridos_leves)::BIGINT AS feridos_leves
    FROM escalas GROUP BY ALL HAVING count(*) >= 5
)
SELECT *, 100.0 * mortos / ocorrencias AS letalidade,
       100.0 * (mortos + feridos_graves) / ocorrencias AS severidade,
       -- Pesos analíticos explícitos de 13, 5 e 1. Não são uma medida de risco por tráfego.
       13 * mortos + 5 * feridos_graves + feridos_leves AS indice_ponderado_total,
       100.0 * indice_ponderado_total / ocorrencias AS indice_ponderado_100,
       ocorrencias >= CASE largura_km WHEN 10 THEN 20 ELSE 30 END AS atende_corte_minimo
FROM grupos;

-- Ranking de intensidade por 100 ocorrências, com empates. Abaixo do corte o rank fica nulo.
CREATE TEMP VIEW trechos_ranqueados AS
WITH ranking AS (
    SELECT largura_km, uf, br, faixa_km,
           dense_rank() OVER (PARTITION BY largura_km ORDER BY indice_ponderado_100 DESC) AS rank_brasil,
           dense_rank() OVER (PARTITION BY largura_km, uf ORDER BY indice_ponderado_100 DESC) AS rank_uf
    FROM trechos WHERE atende_corte_minimo
)
SELECT * FROM trechos LEFT JOIN ranking USING (largura_km, uf, br, faixa_km);

CREATE TEMP VIEW hotspots_10km AS SELECT * FROM trechos_ranqueados WHERE largura_km = 10;
CREATE TEMP VIEW hotspots_20km AS SELECT * FROM trechos_ranqueados WHERE largura_km = 20;
