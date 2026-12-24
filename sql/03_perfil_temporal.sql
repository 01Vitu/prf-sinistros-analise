-- Hora local registrada pela PRF e dia da semana derivado da data na Fase 1.
CREATE TEMP TABLE matriz_hora_dia_uf AS
SELECT regiao, uf, tipo_pista, hora, dia_semana,
       count(*) AS ocorrencias, countif(com_vitima) AS com_vitima,
       sum(mortos)::BIGINT AS mortos, sum(feridos_graves)::BIGINT AS feridos_graves
FROM bat_fechado WHERE uf IS NOT NULL GROUP BY ALL;
