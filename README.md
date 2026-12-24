# Análise de Sinistros em Rodovias Federais do Brasil (PRF)

A Fase 0 prepara a malha das 27 UFs e inspeciona os CSVs. Não há ETL nem dashboard nesta fase. O MVP v1 usará a base **Agrupados por ocorrência**.

## Ambiente local

Use o PowerShell na raiz do projeto. Para recriar o ambiente em uma nova cópia, execute uma vez os comandos abaixo.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
New-Item -ItemType Directory -Force -Path data/raw/ocorrencia,data/raw/pessoa,data/raw/causas_tipos,data/processed
```

## Dados da PRF

Na seção BAT de [Dados Abertos da PRF](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf), baixe os anos desejados. Extraia os arquivos ZIP e preserve os CSVs originais, sem abri-los e salvá-los novamente em planilhas.

| Base | Pasta local | Uso |
| --- | --- | --- |
| Agrupados por ocorrência | `data/raw/ocorrencia/` | MVP v1 |
| Agrupados por pessoa | `data/raw/pessoa/` | Futuro |
| Agrupados por pessoa com todas as causas e tipos | `data/raw/causas_tipos/` | Futuro |

O diagnóstico também aceita CSVs diretamente em `data/raw/` e percorre todas as subpastas. Guarde cada arquivo uma única vez.

```powershell
.\.venv\Scripts\python.exe src\profile_raw.py
```

Com CSVs presentes, consulte `reports/raw_schema_inventory.md` e `reports/raw_schema_inventory.json`. Os relatórios comparam anos dentro de cada tipo e preservam os nomes originais das colunas. A contagem exclui cabeçalho e linhas em branco. Registros com largura divergente entram apenas na contagem. O diagnóstico sinaliza datas ambíguas e usa o primeiro encoding compatível com a leitura integral. CP1252 e Latin-1 podem ser indistinguíveis. Confira os avisos e o [dicionário da PRF](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dicionario-acidentes) antes de qualquer transformação.

Considere a mudança de cobertura em 2015 (e-DAT) e a transição de BR-Brasil para BAT em 2017. Separe causas e tipos dos dois sistemas. Analise anos incompletos separadamente. A base com todas as causas e tipos pode repetir pessoas e ocorrências. As regras de agregação e publicação estão em [AGENTS.md](AGENTS.md).

## Malha das UFs

```powershell
.\.venv\Scripts\python.exe scripts\fetch_geojson.py
```

O comando valida e reutiliza `data/artifacts/br_ufs.geojson`. Na ausência de uma cópia válida, consulta a [API de malhas do IBGE](https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?intrarregiao=UF&formato=application/vnd.geo+json&qualidade=minima) com qualidade mínima, sem especificar qualidade e, por fim, com qualidade intermediária. A chave observada é `properties.codarea`, correspondente a `cod_ibge` em [src/geo_dim.py](src/geo_dim.py).

Para uso offline, mantenha a cópia validada no projeto. Se ela faltar, transfira a malha GeoJSON do IBGE de um computador conectado e indique o caminho local. O comando valida a geometria e os 27 códigos antes de substituir o arquivo.

```powershell
.\.venv\Scripts\python.exe scripts\fetch_geojson.py --local "D:\Downloads\br_ufs.geojson"
```

O dashboard deve ler apenas os artefatos locais. O carregamento da malha não depende de consultas externas em runtime.

## Testes

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Os testes usam a malha local e CSVs temporários. As falhas de rede são simuladas.
