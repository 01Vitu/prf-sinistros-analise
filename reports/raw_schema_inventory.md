# Inventário de CSVs da PRF

Contagem de registros sem cabeçalho e linhas em branco. A codificação é a primeira compatível com o arquivo completo. CP1252 e Latin-1 podem ser indistinguíveis.

## Diferenças por tipo entre anos disponíveis

- ocorrencia 2007 para 2008 — sem mudanças detectadas
- ocorrencia 2008 para 2009 — sem mudanças detectadas
- ocorrencia 2009 para 2010 — sem mudanças detectadas
- ocorrencia 2010 para 2011 — sem mudanças detectadas
- ocorrencia 2011 para 2012 — data_inversa ['%d/%m/%Y'] para ['%Y-%m-%d']
- ocorrencia 2012 para 2013 — sem mudanças detectadas
- ocorrencia 2013 para 2014 — sem mudanças detectadas
- ocorrencia 2014 para 2015 — sem mudanças detectadas
- ocorrencia 2015 para 2016 — removidas ['ano'] | separador_decimal_km ['.'] para [','] | data_inversa ['%Y-%m-%d'] para ['%d/%m/%y']
- ocorrencia 2016 para 2017 — adicionadas ['latitude', 'longitude', 'regional', 'delegacia', 'uop'] | data_inversa ['%d/%m/%y'] para ['%Y-%m-%d']
- ocorrencia 2017 para 2018 — sem mudanças detectadas
- ocorrencia 2018 para 2019 — sem mudanças detectadas
- ocorrencia 2019 para 2020 — sem mudanças detectadas
- ocorrencia 2020 para 2021 — sem mudanças detectadas
- ocorrencia 2021 para 2022 — sem mudanças detectadas
- ocorrencia 2022 para 2023 — sem mudanças detectadas
- ocorrencia 2023 para 2024 — sem mudanças detectadas
- ocorrencia 2024 para 2025 — sem mudanças detectadas
- ocorrencia 2025 para 2026 — sem mudanças detectadas

Atenção às quebras de 2015 (e-DAT) e 2017 (BR-Brasil para BAT). Cabeçalhos iguais não garantem categorias comparáveis.

## ocorrencia/datatran2007.csv

- Tipo e ano — ocorrencia, 2007
- Registros — 127675
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['11/06/2007', '13/08/2007', '12/02/2007'], formatos ['%d/%m/%Y']
- Separador decimal de km — ['.']
- **Aviso** — Valores não interpretados por campo: {'km': 5}.

## ocorrencia/datatran2008.csv

- Tipo e ano — ocorrencia, 2008
- Registros — 141043
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['25/11/2008', '09/11/2008', '27/11/2008'], formatos ['%d/%m/%Y']
- Separador decimal de km — ['.']
- **Aviso** — Valores não interpretados por campo: {'km': 3}.

## ocorrencia/datatran2009.csv

- Tipo e ano — ocorrencia, 2009
- Registros — 158646
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['10/11/2009', '16/10/2009', '20/09/2009'], formatos ['%d/%m/%Y']
- Separador decimal de km — ['.']

## ocorrencia/datatran2010.csv

- Tipo e ano — ocorrencia, 2010
- Registros — 183469
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['29/10/2010', '14/12/2010', '07/03/2010'], formatos ['%d/%m/%Y']
- Separador decimal de km — ['.']

## ocorrencia/datatran2011.csv

- Tipo e ano — ocorrencia, 2011
- Registros — 192326
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['24/10/2011', '28/10/2011', '27/10/2011'], formatos ['%d/%m/%Y']
- Separador decimal de km — ['.']

## ocorrencia/datatran2012.csv

- Tipo e ano — ocorrencia, 2012
- Registros — 184568
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['2012-01-01', '2012-01-02', '2012-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — ['.']
- **Aviso** — Valores não interpretados por campo: {'km': 4}.

## ocorrencia/datatran2013.csv

- Tipo e ano — ocorrencia, 2013
- Registros — 186748
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['2013-01-01', '2013-01-02', '2013-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — ['.']

## ocorrencia/datatran2014.csv

- Tipo e ano — ocorrencia, 2014
- Registros — 169201
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['2014-11-22', '2014-11-20', '2014-11-09'], formatos ['%Y-%m-%d']
- Separador decimal de km — ['.']

## ocorrencia/datatran2015.csv

- Tipo e ano — ocorrencia, 2015
- Registros — 122161
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "ano", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['2015-01-01', '2015-01-02', '2015-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — ['.']

## ocorrencia/datatran2016.csv

- Tipo e ano — ocorrencia, 2016
- Registros — 96363
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos"]`
- data_inversa — amostra ['10/06/16', '01/01/16', '02/01/16'], formatos ['%d/%m/%y']
- Separador decimal de km — [',']

## ocorrencia/datatran2017.csv

- Tipo e ano — ocorrencia, 2017
- Registros — 89567
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2017-01-01', '2017-01-02', '2017-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -1033382874.0, máximo 163.0
- longitude — mínimo -4016764289.0, máximo 717.0

## ocorrencia/datatran2018.csv

- Tipo e ano — ocorrencia, 2018
- Registros — 69333
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2018-01-01', '2018-01-02', '2018-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.689819, máximo 4.428241
- longitude — mínimo -70.744728, máximo -34.82769012

## ocorrencia/datatran2019.csv

- Tipo e ano — ocorrencia, 2019
- Registros — 67558
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2019-01-01', '2019-01-02', '2019-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.689819, máximo 4.46067837
- longitude — mínimo -70.3742981, máximo -34.81498718

## ocorrencia/datatran2020.csv

- Tipo e ano — ocorrencia, 2020
- Registros — 63585
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2020-01-01', '2020-01-02', '2020-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.70607564, máximo 4.442535
- longitude — mínimo -71.19332491, máximo -34.79318082

## ocorrencia/datatran2021.csv

- Tipo e ano — ocorrencia, 2021
- Registros — 64567
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2021-01-01', '2021-01-02', '2021-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.689819, máximo 4.461419
- longitude — mínimo -72.11938008, máximo -34.8282315

## ocorrencia/datatran2022.csv

- Tipo e ano — ocorrencia, 2022
- Registros — 64606
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2022-01-01', '2022-01-02', '2022-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.689819, máximo 4.455691
- longitude — mínimo -71.15962201, máximo -34.8284

## ocorrencia/datatran2023.csv

- Tipo e ano — ocorrencia, 2023
- Registros — 67766
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2023-01-01', '2023-01-02', '2023-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.588291, máximo 4.47628443
- longitude — mínimo -70.26863765, máximo -34.8284

## ocorrencia/datatran2024.csv

- Tipo e ano — ocorrencia, 2024
- Registros — 73202
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2024-01-01', '2024-01-02', '2024-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.68058351, máximo 4.449203
- longitude — mínimo -72.64154792, máximo -32.406822

## ocorrencia/datatran2025.csv

- Tipo e ano — ocorrencia, 2025
- Registros — 72529
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2025-01-01', '2025-01-02', '2025-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.68932614, máximo 4.461419
- longitude — mínimo -72.665988, máximo -34.8278906

## ocorrencia/datatran2026.csv

- Tipo e ano — ocorrencia, 2026
- Registros — 67389
- Codificação — cp1252
- Separador — `';'`
- Colunas originais — `["id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio", "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo", "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados", "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop"]`
- data_inversa — amostra ['2026-01-01', '2026-01-02', '2026-01-03'], formatos ['%Y-%m-%d']
- Separador decimal de km — [',']
- latitude — mínimo -33.68661943, máximo 4.459726
- longitude — mínimo -72.83575058, máximo -34.82843963
