-- O executor registra apenas os Parquets opcionais presentes. No MVP esta consulta
-- inspeciona o catálogo sem resolver nomes de tabelas inexistentes.
CREATE TEMP VIEW bases_opcionais AS
SELECT countif(table_name = 'fato_pessoas') > 0 AS tem_fato_pessoas,
       countif(table_name = 'bridge_causas_tipos') > 0 AS tem_bridge_causas_tipos
FROM information_schema.tables;

-- v2/v3: verificar unicidade por ano e id antes de qualquer junção com a fato.
-- Definir e testar a chave de pessoa conforme o inventário específico da base.
-- Na ponte, deduplicar as chaves na granularidade da pergunta e filtrar com EXISTS.
-- Nunca somar vítimas ou contar ocorrências diretamente na ponte.
