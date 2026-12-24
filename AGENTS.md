# Análise de Sinistros em Rodovias Federais do Brasil (PRF)

## Escopo e ambiente

- Cubra as 27 UFs e sincronize os filtros globais entre páginas. Use a dimensão canônica de `src/geo_dim.py`.
- Use Windows PowerShell, Python em `.venv`, DuckDB, Parquet e Streamlit. Não use PostgreSQL nem Docker.
- A Fase 0 cobre estrutura, malha e diagnóstico, sem ETL. O MVP v1 usa apenas **Agrupados por ocorrência**. Mantenha separados os dados por pessoa e os de todas as causas e tipos.

## Integridade e comparabilidade

- Nunca assuma nomes de colunas, encodings ou formatos de data. Inspecione o cabeçalho real e os valores de cada arquivo antes de interpretar o conteúdo. Preserve os originais em `data/raw/`.
- Nunca some vítimas ou ocorrências diretamente em **Todas as causas e tipos**. Uma combinação de causas e tipos pode multiplicar linhas (fan-out). Verifique as chaves e a granularidade antes de qualquer agregação ou junção.
- Documente e sinalize a quebra de 2015 (e-DAT), que afeta a cobertura de sinistros sem vítimas, e a mudança de sistema em 2017 (BR-Brasil → BAT). Nunca unifique `causa_acidente` ou `tipo_acidente` entre os períodos até 2016 e a partir de 2017.
- Separe o ano corrente incompleto (por exemplo, 2026) dos anos fechados nos rankings e nas comparações anuais (YoY). Identifique o período parcial e compare apenas janelas equivalentes.

## Dashboard e publicação

- Use `st.navigation` e `st.Page` com `app_pages/`. Nunca crie `pages/`. Nunca use `use_container_width` (depreciado). Use `width="stretch"` ou `width="content"`.
- Em mapas Plotly 7+, use exclusivamente `px.choropleth_map`, `px.scatter_map` ou `go.Scattermap` com `map_style="carto-positron"`. É proibido usar `scatter_mapbox`, `choropleth_mapbox`, `density_mapbox`, `go.Scattermapbox`, `go.Choroplethmapbox` ou `mapbox_style`.
- Não faça requisições HTTP externas em runtime do dashboard. Prepare a malha antecipadamente com `scripts/fetch_geojson.py` e leia o arquivo local. Não habilite camadas que dependam de downloads externos em runtime.
- Gere figuras estáticas do README com Matplotlib. Não use Chrome nem Kaleido.
- Versione `reports/figures/` e `data/artifacts/`. Nunca publique dados individuais brutos ou processados em `data/artifacts/`. Restrinja essa pasta à malha e a agregados para publicação, com meta total inferior a 25 MB no Streamlit Community Cloud.
