-- O agrupamento integral ocorreu antes dos casts. As colunas com prefixo _
-- são auxiliares da auditoria e não integram o Parquet de ocorrências.
CREATE TEMP MACRO limpo(s) AS
    CASE WHEN lower(trim(s)) NOT IN ('', 'na', '(null)', 'null') THEN trim(s) END;

CREATE TEMP TABLE normalizada AS
WITH tipos AS (
    SELECT _ano_arquivo, _n, _km_original,
           limpo(id) AS id,
           data_inversa, year(data_inversa)::INTEGER AS ano,
           month(data_inversa)::INTEGER AS mes,
           strftime(data_inversa, '%Y-%m') AS ano_mes,
           dayofyear(data_inversa)::INTEGER AS dia_ano,
           ['segunda-feira','terça-feira','quarta-feira','quinta-feira',
            'sexta-feira','sábado','domingo'][isodow(data_inversa)] AS dia_semana,
           limpo(horario)::TIME AS horario,
           upper(limpo(uf)) AS uf, limpo(br) AS br, km,
           limpo(municipio) AS municipio,
           trim(causa_acidente) AS causa_acidente, trim(tipo_acidente) AS tipo_acidente,
           limpo(classificacao_acidente) AS classificacao_acidente,
           limpo(fase_dia) AS fase_dia, limpo(sentido_via) AS sentido_via,
           limpo(condicao_meteorologica) AS condicao_meteorologica,
           limpo(tipo_pista) AS tipo_pista,
           CASE WHEN limpo(tracado_via) IS NOT NULL THEN tracado_via END AS tracado_via,
           CASE WHEN year(data_inversa) >= 2017 AND lower(trim(uso_solo)) = 'sim' THEN 'Urbano'
                WHEN year(data_inversa) >= 2017 AND lower(trim(uso_solo)) = 'não' THEN 'Rural'
                ELSE limpo(uso_solo) END AS uso_solo,
           limpo(pessoas)::INTEGER AS pessoas, limpo(mortos)::INTEGER AS mortos,
           limpo(feridos_leves)::INTEGER AS feridos_leves,
           limpo(feridos_graves)::INTEGER AS feridos_graves,
           limpo(ilesos)::INTEGER AS ilesos, limpo(ignorados)::INTEGER AS ignorados,
           limpo(feridos)::INTEGER AS feridos, limpo(veiculos)::INTEGER AS veiculos,
           limpo(latitude) AS _lat, limpo(longitude) AS _lon,
           try_cast(replace(_lat, ',', '.') AS DOUBLE) AS lat,
           try_cast(replace(_lon, ',', '.') AS DOUBLE) AS lon,
           limpo(regional) AS regional, limpo(delegacia) AS delegacia, limpo(uop) AS uop
    FROM ocorrencia
)
SELECT t.* EXCLUDE (lat, lon, _lat, _lon), g.nome_uf, g.cod_ibge, g.regiao,
       hour(horario)::INTEGER AS hora,
       ano >= 2017 AS eh_periodo_bat,
       CASE WHEN ano >= 2017 THEN 'BAT' ELSE 'BR-Brasil' END AS taxonomia_causa,
       CASE WHEN lat BETWEEN -90 AND 90 THEN lat END AS latitude,
       CASE WHEN lon BETWEEN -180 AND 180 THEN lon END AS longitude,
       _lat IS NOT NULL AND NOT coalesce(lat BETWEEN -90 AND 90, false) AS _lat_anulada,
       _lon IS NOT NULL AND NOT coalesce(lon BETWEEN -180 AND 180, false) AS _lon_anulada,
       coalesce(lat BETWEEN -35 AND 6 AND lon BETWEEN -75 AND -33, false) AS coord_valida_br,
       mortos > 0 OR feridos > 0 AS com_vitima,
       mortos > 0 OR feridos_graves > 0 AS eh_grave_ou_fatal,
       mortos > 0 AS eh_fatal,
       floor(km / 10) * 10 AS faixa_km_10, floor(km / 20) * 20 AS faixa_km_20,
       dia_semana IN ('sábado', 'domingo') AS eh_fim_semana
FROM tipos t LEFT JOIN dim_uf g ON t.uf = g.uf;

CREATE TEMP VIEW cobertura AS
SELECT ano, min(data_inversa) AS data_min, max(data_inversa) AS data_max,
       min(data_inversa) = make_date(ano, 1, 1)
       AND max(data_inversa) = make_date(ano, 12, 31) AS eh_ano_completo
FROM normalizada GROUP BY ano;
