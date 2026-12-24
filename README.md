# Análise de sinistros em rodovias federais do Brasil | PRF

**Quais trechos merecem uma investigação de segurança viária?** O painel cruza frequência, gravidade e localização de **2.262.302 sinistros** nas **27 UFs**. A série começa em 2007 e vai até 30/11/2026. O ranking compara trechos de 10 e 20 km nos nove anos completos do BAT, de 2017 a 2025.

**Streamlit Community Cloud** · _Link a inserir após a publicação_
[Executar localmente](#reprodutibilidade-windows-powershell) · [Auditoria dos dados](reports/data_quality_report.md) · [Consultas SQL](sql/) · [Testes](tests/)

**Stack** · Python 3.12 · DuckDB · Parquet · Streamlit 1.69 · Plotly 7.3 · statsmodels · Matplotlib

## Principais achados

1. **Gravidade nacional.** Entre 2017 e 2025, **168.835 dos 632.713 sinistros (26,68%)** tiveram pelo menos uma morte ou um ferimento grave.
2. **Prioridades regionais.** O Sudeste concentrou o maior volume, com **195.567 sinistros**. O Nordeste teve a maior letalidade, com **11,84 mortos por 100 sinistros**, ante 8,03 no Brasil.
3. **Trechos para triagem.** Dos 4.195 trechos de 10 km com pelo menos 20 registros, **734** superaram simultaneamente as medianas de frequência e severidade.
4. **Sensibilidade do ranking.** Com corte de 20 registros, a BR-020/BA, do km 80 até antes do 90, liderou o índice ponderado com **17 mortes em 20 sinistros**. Ao exigir 100 registros, a liderança passa à BR-232/PE, do km 190 até antes do 200, com **33 mortes em 118 sinistros**.
5. **Tipo de pista.** Entre os sinistros registrados, a razão de chances ajustada de desfecho grave ou fatal em pista simples frente à dupla foi **1,587** (IC 95% de 1,567 a 1,607), com controle por região e demais fatores do modelo.

### Janeiro a novembro de 2025 e 2026

O comparativo acumulado no ano (YTD) usa os mesmos onze meses. O painel exclui 2026 dos rankings e das variações entre anos fechados.

| Indicador | 2025 | 2026 | Diferença | Variação |
|---|---:|---:|---:|---:|
| Sinistros | 65.741 | 67.389 | +1.648 | +2,51% |
| Com vítima | 55.663 | 56.926 | +1.263 | +2,27% |
| Mortos | 5.471 | 5.612 | +141 | +2,58% |
| Feridos graves | 18.165 | 18.439 | +274 | +1,51% |
| Feridos leves | 57.285 | 58.794 | +1.509 | +2,63% |

**Conferência oficial de 2025.** Os quatro totais anuais coincidem em 100% com a [página 13 do Anuário Estatístico PRF 2025](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/diest-arquivos/anuario-2025_final.html/@@display-file/file#page=13). Foram 72.529 sinistros, 63.532 feridos leves, 20.018 graves e 6.043 mortos. Em 2024, os CSVs registram 46 sinistros, 41 feridos leves, 28 graves e 3 mortos a mais. As diferenças foram preservadas na [conferência anual](data/artifacts/annual_sanity.parquet).

As contagens são integrais. Taxas e percentuais usam duas casas decimais, razões de chances e intervalos usam três. Os cálculos precedem o arredondamento. [Métricas](data/artifacts/metrics_summary.json) · [Modelo](data/artifacts/stats_meta.json) · [Coeficientes e intervalos](data/artifacts/stats_logit_or.csv) · [Qualidade](data/artifacts/quality_summary.json)

## Prévia visual

![Série de 2007 a 2025 com sinistros totais, sinistros com vítimas e mortes. As linhas verticais marcam e-DAT e BAT.](reports/figures/serie_historica_quebras.png)

![O Sudeste lidera em volume e o Nordeste em mortes por 100 sinistros no recorte BAT completo.](reports/figures/comparativo_regioes_ufs.png)

![Frequência e severidade em 4.195 trechos de 10 km. Em laranja, 734 trechos acima das duas medianas.](reports/figures/frequencia_vs_severidade_trechos.png)

![Letalidade bruta por pista e razões de chances ajustadas de morte ou ferimento grave, com intervalos de confiança de 95%.](reports/figures/pista_e_odds_ratios.png)

## Recomendações Práticas

- **Priorizar a vistoria.** Começar pelos trechos acima das duas medianas. A severidade soma mortos e feridos graves por 100 sinistros. A letalidade considera apenas mortos no numerador.
- **Testar a estabilidade.** Repetir a classificação com cortes de 20, 50 e 100 sinistros e comparar trechos de 10 e 20 km. O índice atribui 13 pontos por morte, 5 por ferido grave e 1 por ferido leve, normalizados por 100 sinistros. São pesos analíticos do projeto.
- **Validar em campo.** Antes de recomendar investimentos, consultar contagens de tráfego, características da via e histórico de intervenções. Um evento com muitas vítimas pode dominar a taxa em um trecho com poucos registros.

## Armadilhas de Dados Tratadas

| Questão | Tratamento |
|---|---|
| Mudanças históricas | O e-DAT em 2015 alterou a cobertura dos sinistros sem vítimas. A migração de BR-Brasil para BAT em 2017 separou as taxonomias. Causas e tipos permanecem separados. |
| Datas e km | O [inventário](reports/raw_schema_inventory.md) registra três mudanças em `data_inversa` — dia/mês/ano até 2011, ISO em 2012–2015, dia/mês/ano curto em 2016 e ISO desde 2017. O decimal de km passou de ponto a vírgula em 2016. O ano vem da data. |
| Quilometragem | A fato contém **31 km nulos**. Os **12 nulos originais** de 2007, 2008 e 2012 também têm UF e BR ausentes. Entram na série nacional e ficam fora dos recortes geográficos. O ETL converteu **19 valores negativos** de 2008 a 2014 em `NULL`, preservando a UF e a BR. Nenhuma ocorrência foi descartada e os hotspots do BAT permanecem inalterados. |
| Geografia | Em 2017, 33 registros tiveram coordenadas inválidas anuladas. No BAT fechado, 1.407 registros saem por BR inválida. Outros 53 contam nos trechos e ficam fora das medianas dos mapas. |
| Duplicação | As 35 chaves repetidas de ano e ID pertencem ao período anterior a 2017. As 70 linhas diferem em atributos. A v1 usa a causa principal de cada ocorrência e evita multiplicação por causas secundárias. |

## Limitações

**Volume e risco.** Sem volume médio diário (VMD), não há denominador para estimar risco por veículo. Os pontos no mapa representam medianas geográficas. A pista predominante descreve o trecho e pode diferir da pista de cada sinistro.

**Interpretação estatística.** O Logit com controle geográfico por `C(regiao)` teve pseudo-R² de McFadden de **0,02572**. O ganho de ajuste sobre um modelo só com intercepto foi pequeno. O desenho exclui tipo de acidente e faltam velocidade, veículo por envolvido, cinto, capacete e VMD. Essas lacunas podem limitar o ajuste. O pseudo-R² baixo, por si só, não invalida os ORs ajustados. Eles descrevem associações condicionais entre sinistros registrados, sem demonstrar causalidade.

## Decisões de Arquitetura

1. O [ETL local](src/etl.py) confere os CSVs com o inventário, usa DuckDB e grava a fato em Parquet. Os arquivos individuais permanecem fora do Git.
2. A [análise](src/analyze.py) executa SQL e [modelos estatísticos](src/stats_models.py). O pacote versionado contém **16 artefatos** (826.514 bytes, cerca de 0,83 MB), incluindo agregados, metadados e malha. O painel usa [leitura local com cache](src/ui_data.py).
3. Os [mapas](src/ui_charts.py) usam a malha vetorial do [IBGE v3](https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=UF&formato=application/vnd.geo+json&qualidade=minima). A correspondência entre `cod_ibge` e `properties.codarea` cobre as 27 UFs. O fundo funciona offline, sem requisições HTTP externas e sem traçado viário de fundo.

## Reprodutibilidade (Windows PowerShell)

### Abrir o painel com os dados publicados

Na raiz do repositório, use o Python 3.12. Os artefatos já acompanham o projeto.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Recriar os dados e as figuras

Esta etapa é opcional e substitui os resultados locais. Trabalhe em uma cópia separada para preservar a referência. A PRF pode revisar arquivos, especialmente o ano parcial.

```powershell
New-Item -ItemType Directory -Force -Path data/raw/ocorrencia,data/raw/pessoa,data/raw/causas_tipos,data/processed
.\.venv\Scripts\python.exe scripts\download_prf.py --tipo ocorrencia --anos 2007-2026 --dry-run
.\.venv\Scripts\python.exe -m pip install gdown
.\.venv\Scripts\python.exe scripts\download_prf.py --tipo ocorrencia --anos 2007-2026
```

O `gdown` é opcional, exclusivo dos links do Google Drive e fica fora de `requirements.txt`. Em caso de bloqueio, baixe **Agrupados por ocorrência** em [Dados Abertos da PRF](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf) e extraia uma única cópia de cada CSV em `data/raw/ocorrencia/`. Preserve os nomes e a codificação originais.

```powershell
.\.venv\Scripts\python.exe scripts\fetch_geojson.py
.\.venv\Scripts\python.exe src\profile_raw.py
.\.venv\Scripts\python.exe src\etl.py
.\.venv\Scripts\python.exe src\analyze.py
.\.venv\Scripts\python.exe src\make_figures.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m streamlit run app.py
```

A malha válida é reutilizada. Para gerar apenas as quatro imagens a 180 dpi, execute `src\make_figures.py` com o Python da venv. Os testes de regressão usam a fotografia dos dados até 30/11/2026. Investigue diferenças antes de atualizar os valores de referência.

## Roadmap

- **v2 · Todas as causas e tipos.** Usar a ponte `bridge_causas_tipos` sem fan-out, com chaves distintas ou `EXISTS` e testes de conservação dos totais.
- **v3 · Veículos e vítimas.** Validar a chave de cada pessoa e cada veículo antes de cruzar os dados com ocorrências. Publicar somente agregados.
