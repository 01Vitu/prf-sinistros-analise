# Qualidade dos dados de sinistros da PRF

Foram lidos **2.262.302 registros** de 20 CSVs de ocorrências. A fato contém **2.262.302 linhas** e ocupa 48,03 MB. Duplicatas integrais removidas — 0.

## Cobertura e reconciliação

Lidas, removidas e datas divergentes usam o ano do arquivo. Gravadas e os demais indicadores usam o ano de data_inversa. A cobertura é considerada completa se incluir 1º de janeiro e 31 de dezembro. Essa regra não garante a ausência de lacunas intermediárias. Exclua períodos parciais de rankings e comparações anuais de anos fechados.

| Ano | Lidas | Removidas | Gravadas | Datas divergentes | Mínimo | Máximo | Completo | UFs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2007 | 127.675 | 0 | 127.675 | 0 | 2007-01-01 | 2007-12-31 | Sim | 27 |
| 2008 | 141.043 | 0 | 141.043 | 0 | 2008-01-01 | 2008-12-31 | Sim | 27 |
| 2009 | 158.646 | 0 | 158.646 | 0 | 2009-01-01 | 2009-12-31 | Sim | 27 |
| 2010 | 183.469 | 0 | 183.469 | 0 | 2010-01-01 | 2010-12-31 | Sim | 27 |
| 2011 | 192.326 | 0 | 192.326 | 0 | 2011-01-01 | 2011-12-31 | Sim | 27 |
| 2012 | 184.568 | 0 | 184.568 | 0 | 2012-01-01 | 2012-12-31 | Sim | 27 |
| 2013 | 186.748 | 0 | 186.748 | 0 | 2013-01-01 | 2013-12-31 | Sim | 27 |
| 2014 | 169.201 | 0 | 169.201 | 0 | 2014-01-01 | 2014-12-31 | Sim | 27 |
| 2015 | 122.161 | 0 | 122.161 | 0 | 2015-01-01 | 2015-12-31 | Sim | 27 |
| 2016 | 96.363 | 0 | 96.363 | 0 | 2016-01-01 | 2016-12-31 | Sim | 27 |
| 2017 | 89.567 | 0 | 89.567 | 0 | 2017-01-01 | 2017-12-31 | Sim | 27 |
| 2018 | 69.333 | 0 | 69.333 | 0 | 2018-01-01 | 2018-12-31 | Sim | 27 |
| 2019 | 67.558 | 0 | 67.558 | 0 | 2019-01-01 | 2019-12-31 | Sim | 27 |
| 2020 | 63.585 | 0 | 63.585 | 0 | 2020-01-01 | 2020-12-31 | Sim | 27 |
| 2021 | 64.567 | 0 | 64.567 | 0 | 2021-01-01 | 2021-12-31 | Sim | 27 |
| 2022 | 64.606 | 0 | 64.606 | 0 | 2022-01-01 | 2022-12-31 | Sim | 27 |
| 2023 | 67.766 | 0 | 67.766 | 0 | 2023-01-01 | 2023-12-31 | Sim | 27 |
| 2024 | 73.202 | 0 | 73.202 | 0 | 2024-01-01 | 2024-12-31 | Sim | 27 |
| 2025 | 72.529 | 0 | 72.529 | 0 | 2025-01-01 | 2025-12-31 | Sim | 27 |
| 2026 | 67.389 | 0 | 67.389 | 0 | 2026-01-01 | 2026-11-30 | Não | 27 |

UFs identificadas (27/27) — AC, AL, AM, AP, BA, CE, DF, ES, GO, MA, MG, MS, MT, PA, PB, PE, PI, PR, RJ, RN, RO, RR, RS, SC, SE, SP, TO. A junção à esquerda com src/geo_dim.py preserva registros sem correspondência.

**Alerta de UF** — 12 nulas e 0 siglas fora da dimensão.

## Conferência com o Anuário Estatístico PRF 2025

[Série histórica nacional, página 13](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/diest-arquivos/anuario-2025_final.html/@@display-file/file#page=13). A diferença em unidades é o valor observado menos o oficial. O percentual usa o oficial como denominador. Nenhuma contagem foi ajustada para coincidir com o Anuário.

| Ano | Indicador | Parquet | PRF | Diferença | Dif. absoluta | Dif. % |
| --- | --- | --- | --- | --- | --- | --- |
| 2024 | sinistros | 73.202 | 73.156 | 46 | 46 | 0,0629% |
| 2024 | feridos_leves | 64.223 | 64.182 | 41 | 41 | 0,0639% |
| 2024 | feridos_graves | 20.372 | 20.344 | 28 | 28 | 0,1376% |
| 2024 | mortos | 6.163 | 6.160 | 3 | 3 | 0,0487% |
| 2025 | sinistros | 72.529 | 72.529 | 0 | 0 | 0,0000% |
| 2025 | feridos_leves | 63.532 | 63.532 | 0 | 0 | 0,0000% |
| 2025 | feridos_graves | 20.018 | 20.018 | 0 | 0 | 0,0000% |
| 2025 | mortos | 6.043 | 6.043 | 0 | 0 | 0,0000% |

## Duplicatas e consistência

A deduplicação compara todos os campos brutos de cada arquivo antes das conversões. A chave ano + id é auditada antes e depois. Excesso conta as linhas além da primeira por chave com id preenchido. Registros distintos permanecem na fato. A coluna de divergências compara feridos com a soma de leves e graves sem modificar os valores.

| Ano | Chaves repetidas | Excesso antes | Excesso depois | Divergências de feridos |
| --- | --- | --- | --- | --- |
| 2007 | 4 | 4 | 4 | 0 |
| 2008 | 5 | 5 | 5 | 0 |
| 2009 | 0 | 0 | 0 | 0 |
| 2010 | 4 | 4 | 4 | 0 |
| 2011 | 4 | 4 | 4 | 0 |
| 2012 | 7 | 7 | 7 | 0 |
| 2013 | 3 | 3 | 3 | 0 |
| 2014 | 4 | 4 | 4 | 0 |
| 2015 | 3 | 3 | 3 | 0 |
| 2016 | 1 | 1 | 1 | 0 |
| 2017 | 0 | 0 | 0 | 0 |
| 2018 | 0 | 0 | 0 | 0 |
| 2019 | 0 | 0 | 0 | 0 |
| 2020 | 0 | 0 | 0 | 0 |
| 2021 | 0 | 0 | 0 | 0 |
| 2022 | 0 | 0 | 0 | 0 |
| 2023 | 0 | 0 | 0 | 0 |
| 2024 | 0 | 0 | 0 | 0 |
| 2025 | 0 | 0 | 0 | 0 |
| 2026 | 0 | 0 | 0 | 0 |

Após a deduplicação, há **35 linhas excedentes por ano + id**. A tabela indica em quantas chaves cada campo original normalizado varia. Uma chave pode aparecer em mais de um campo. Considere o risco de contar vítimas mais de uma vez antes de agregar ou juntar essas linhas.

| Campo | Chaves com valores distintos |
| --- | --- |
| fase_dia | 1 |
| condicao_meteorologica | 14 |
| tipo_pista | 13 |
| tracado_via | 6 |
| uso_solo | 7 |

## Rodovias e coordenadas

BR permanece textual, com 12 nulos e 1.615 valores iguais a 0 preservados. O km é DOUBLE. Valores negativos, não finitos ou ilegíveis ficam como NULL. A tabela mostra os valores originais agrupados.

| Ano | km original | Quantidade |
| --- | --- | --- |
| 2007 | (null) | 5 |
| 2008 | (null) | 3 |
| 2008 | -124.7 | 1 |
| 2008 | -687.4 | 1 |
| 2009 | -124.7 | 1 |
| 2009 | -192.6 | 1 |
| 2009 | -213.2 | 1 |
| 2009 | -631.3 | 1 |
| 2009 | -687.4 | 3 |
| 2012 | (null) | 4 |
| 2012 | -120.1 | 1 |
| 2012 | -137.2 | 1 |
| 2012 | -574.5 | 1 |
| 2012 | -870.3 | 1 |
| 2013 | -128.2 | 1 |
| 2013 | -136.1 | 1 |
| 2013 | -456.3 | 1 |
| 2014 | -129.7 | 1 |
| 2014 | -143.7 | 1 |
| 2014 | -831.5 | 1 |

Latitude e longitude são anuladas separadamente fora dos intervalos de −90 a 90 e −180 a 180 ou quando não numéricas. Ausências originais não contam como anulações. Linhas afetadas contam a união dos dois erros. O retângulo de −35 a 6 e −75 a −33 é uma aproximação geográfica, sem teste de fronteira. Até 2016 não há coordenadas.

| Ano | km nulo | BR nula | BR 0 | UF nula | UF inválida | Lat. anulada | Lon. anulada | Linhas afetadas | Pares no retângulo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2007 | 5 | 5 | 0 | 5 | 0 | 0 | 0 | 0 | 0 |
| 2008 | 5 | 3 | 6 | 3 | 0 | 0 | 0 | 0 | 0 |
| 2009 | 7 | 0 | 48 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2010 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2011 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2012 | 8 | 4 | 8 | 4 | 0 | 0 | 0 | 0 | 0 |
| 2013 | 3 | 0 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2014 | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2015 | 0 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2016 | 0 | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2017 | 0 | 0 | 146 | 0 | 0 | 5 | 33 | 33 | 89.514 |
| 2018 | 0 | 0 | 115 | 0 | 0 | 0 | 0 | 0 | 69.333 |
| 2019 | 0 | 0 | 98 | 0 | 0 | 0 | 0 | 0 | 67.558 |
| 2020 | 0 | 0 | 162 | 0 | 0 | 0 | 0 | 0 | 63.585 |
| 2021 | 0 | 0 | 171 | 0 | 0 | 0 | 0 | 0 | 64.567 |
| 2022 | 0 | 0 | 199 | 0 | 0 | 0 | 0 | 0 | 64.606 |
| 2023 | 0 | 0 | 160 | 0 | 0 | 0 | 0 | 0 | 67.766 |
| 2024 | 0 | 0 | 189 | 0 | 0 | 0 | 0 | 0 | 73.201 |
| 2025 | 0 | 0 | 167 | 0 | 0 | 0 | 0 | 0 | 72.529 |
| 2026 | 0 | 0 | 134 | 0 | 0 | 0 | 0 | 0 | 67.389 |

**2017** teve 5 latitudes e 33 longitudes anuladas em 33 linhas.

## Nulos por coluna crítica e ano

Percentuais calculados sobre as linhas gravadas. Os 100% de ausência nos cinco campos introduzidos pelo BAT são estruturais até 2016.

| Ano | id | data_inversa | horario | uf | cod_ibge | br |
| --- | --- | --- | --- | --- | --- | --- |
| 2007 | 0,0000% | 0,0000% | 0,0000% | 0,0039% | 0,0039% | 0,0039% |
| 2008 | 0,0000% | 0,0000% | 0,0000% | 0,0021% | 0,0021% | 0,0021% |
| 2009 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2010 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2011 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2012 | 0,0000% | 0,0000% | 0,0000% | 0,0022% | 0,0022% | 0,0022% |
| 2013 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2014 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2015 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2016 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2017 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2018 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2019 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2020 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2021 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2022 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2023 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2024 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2025 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2026 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |

| Ano | km | municipio | causa_acidente | tipo_acidente | classificacao_acidente | condicao_meteorologica |
| --- | --- | --- | --- | --- | --- | --- |
| 2007 | 0,0039% | 0,0000% | 0,0000% | 0,0000% | 0,0039% | 0,0180% |
| 2008 | 0,0035% | 0,0000% | 0,0000% | 0,0000% | 0,0007% | 0,0035% |
| 2009 | 0,0044% | 0,0000% | 0,0000% | 0,0000% | 0,0013% | 0,0025% |
| 2010 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0060% |
| 2011 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0021% | 0,0016% |
| 2012 | 0,0043% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0027% |
| 2013 | 0,0016% | 0,0000% | 0,0000% | 0,0000% | 0,0005% | 0,0000% |
| 2014 | 0,0018% | 0,0000% | 0,0000% | 0,0000% | 0,0065% | 0,0024% |
| 2015 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0008% | 0,0025% |
| 2016 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0010% | 0,0031% |
| 2017 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0011% | 0,0000% |
| 2018 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0014% | 0,0000% |
| 2019 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0015% | 0,0000% |
| 2020 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0031% | 0,0000% |
| 2021 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0015% | 0,0000% |
| 2022 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0015% | 0,0000% |
| 2023 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0015% | 0,0000% |
| 2024 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0014% | 0,0000% |
| 2025 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0014% | 0,0000% |
| 2026 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0015% | 0,0000% |

| Ano | tracado_via | uso_solo | mortos | feridos | feridos_leves | feridos_graves |
| --- | --- | --- | --- | --- | --- | --- |
| 2007 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2008 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2009 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2010 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2011 | 0,0016% | 0,0016% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2012 | 0,0011% | 0,0011% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2013 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2014 | 0,0018% | 0,0018% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2015 | 0,0016% | 0,0016% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2016 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2017 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2018 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2019 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2020 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2021 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2022 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2023 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2024 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2025 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2026 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |

| Ano | latitude | longitude | regional | delegacia | uop |
| --- | --- | --- | --- | --- | --- |
| 2007 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2008 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2009 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2010 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2011 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2012 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2013 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2014 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2015 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2016 | 100,0000% | 100,0000% | 100,0000% | 100,0000% | 100,0000% |
| 2017 | 0,0056% | 0,0368% | 0,0000% | 0,0000% | 0,0000% |
| 2018 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2019 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2020 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2021 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2022 | 0,0000% | 0,0000% | 0,0031% | 0,0031% | 0,0031% |
| 2023 | 0,0000% | 0,0000% | 0,0192% | 0,0192% | 0,0192% |
| 2024 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2025 | 0,0000% | 0,0000% | 0,0000% | 0,0000% | 0,0000% |
| 2026 | 0,0000% | 0,0000% | 0,0015% | 0,0015% | 0,0015% |

## Atributos do traçado

A string original é preservada. Cada atributo separado por ponto e vírgula gera uma flag por correspondência exata após aparar espaços. Uma ocorrência pode ter várias flags. Ausência de traçado produz flags falsas.

| Token | Flag | BR-Brasil | BAT |
| --- | --- | --- | --- |
| Aclive | tracado_aclive | 0 | 45.321 |
| Cruzamento | tracado_cruzamento | 101.924 | 0 |
| Curva | tracado_curva | 337.698 | 132.369 |
| Declive | tracado_declive | 0 | 57.697 |
| Desvio Temporário | tracado_desvio_temporario | 0 | 2.453 |
| Em Obras | tracado_em_obras | 0 | 10.964 |
| Interseção de Vias | tracado_intersecao_de_vias | 0 | 43.699 |
| Ponte | tracado_ponte | 0 | 6.426 |
| Reta | tracado_reta | 1.122.568 | 480.413 |
| Retorno Regulamentado | tracado_retorno_regulamentado | 0 | 13.926 |
| Rotatória | tracado_rotatoria | 0 | 16.609 |
| Túnel | tracado_tunel | 0 | 338 |
| Viaduto | tracado_viaduto | 0 | 9.229 |

## Transformações e limites históricos

O ETL confere o cabeçalho e o total de registros com reports/raw_schema_inventory.json. Os nomes passam a snake_case sem acentos. A grafia condicao_metereologica observada nos arquivos é corrigida para condicao_meteorologica. A forma acentuada condição_meteorologica também converge para esse nome.

O ano original, presente até 2015, é ignorado na derivação. Data e dia da semana vêm de data_inversa, hora vem de horario e ano_mes segue AAAA-MM. As datas e o separador decimal de km seguem o perfil individual de cada CSV.

| Arquivo | Encoding | Delimitador | Formato de data | Decimal de km |
| --- | --- | --- | --- | --- |
| datatran2007.csv | cp1252 | ; | %d/%m/%Y | . |
| datatran2008.csv | cp1252 | ; | %d/%m/%Y | . |
| datatran2009.csv | cp1252 | ; | %d/%m/%Y | . |
| datatran2010.csv | cp1252 | ; | %d/%m/%Y | . |
| datatran2011.csv | cp1252 | ; | %d/%m/%Y | . |
| datatran2012.csv | cp1252 | ; | %Y-%m-%d | . |
| datatran2013.csv | cp1252 | ; | %Y-%m-%d | . |
| datatran2014.csv | cp1252 | ; | %Y-%m-%d | . |
| datatran2015.csv | cp1252 | ; | %Y-%m-%d | . |
| datatran2016.csv | cp1252 | ; | %d/%m/%y | , |
| datatran2017.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2018.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2019.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2020.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2021.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2022.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2023.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2024.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2025.csv | cp1252 | ; | %Y-%m-%d | , |
| datatran2026.csv | cp1252 | ; | %Y-%m-%d | , |

Campos vazios, (null), null e NA são tratados como ausências nas dimensões descritivas. Causa e tipo recebem apenas remoção de espaços externos. Em uso_solo, Sim vira Urbano e Não vira Rural no BAT. Latitude, longitude, regional, delegacia e uop surgem em 2017.

O e-DAT em 2015 afeta a cobertura dos sinistros sem vítimas. A mudança de BR-Brasil para BAT em 2017 separa as taxonomias. Não compare causas e tipos como categorias equivalentes entre os dois períodos.

## Bases complementares

Nenhum CSV de pessoas ou de todas as causas e tipos foi encontrado.
