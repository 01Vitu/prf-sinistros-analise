-- As categorias do BAT permanecem na taxonomia original. Preservar os grupos nulos.
CREATE TEMP TABLE perfil_fatores_uf AS
SELECT regiao, uf, tipo_pista, uso_solo, fase_dia, condicao_meteorologica, tipo_acidente,
       count(*)::INTEGER AS ocorrencias, countif(com_vitima)::INTEGER AS com_vitima,
       sum(mortos)::INTEGER AS mortos, sum(feridos_graves)::INTEGER AS feridos_graves,
       countif(eh_grave_ou_fatal)::INTEGER AS grave_ou_fatal
FROM bat_fechado GROUP BY ALL;

-- Uma causa principal por linha da fato. Nenhum JOIN com a ponte de todas as causas.
-- Manter todas as causas permite recalcular o top N depois de aplicar filtros.
CREATE TEMP TABLE causas_top_bat_uf AS
SELECT regiao, uf, tipo_pista, causa_acidente, count(*) AS ocorrencias,
       countif(com_vitima) AS com_vitima, sum(mortos)::BIGINT AS mortos,
       sum(feridos_graves)::BIGINT AS feridos_graves, countif(eh_grave_ou_fatal) AS grave_ou_fatal
FROM bat_fechado GROUP BY ALL;
