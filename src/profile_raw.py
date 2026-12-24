"""Inventário de CSVs da PRF. Apenas leitura dos dados brutos, sem ETL."""

import codecs
import csv
import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
REPORTS = ROOT / "reports"


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", texto).strip("_")


def identificar_tipo(caminho, campos):
    nome = normalizar(caminho)
    if ({"causa_principal", "ordem_tipo_acidente", "ordem_causa_acidente"} & campos
            or "todas_causas" in nome or "todas_as_causas" in nome
            or "causas_tipos" in nome or "causas_e_tipos" in nome):
        return "causas_tipos"
    if {"pesid", "id_pessoa", "tipo_envolvido", "estado_fisico", "sexo", "idade"} & campos:
        return "pessoa"
    if "pessoa" in nome:
        return "pessoa"
    if ("datatran" in nome or "ocorrencia" in nome
            or {"pessoas", "feridos", "feridos_leves", "ilesos", "veiculos", "mortos"} & campos):
        return "ocorrencia"
    if re.search(r"acidentes_?20\d{2}", nome):
        return "pessoa"
    return "indeterminado"


def detectar_separador(linha):
    # Examina só o cabeçalho, evitando contar as vírgulas decimais dos registros.
    def largura(separador):
        return len(next(csv.reader([linha], delimiter=separador)))

    separador = max((";", ",", "\t", "|"), key=largura)
    return separador if largura(separador) > 1 else None


@lru_cache(maxsize=4096)
def interpretar_data(valor):
    """Retorna todos os formatos compatíveis, inclusive datas dia/mês ambíguas."""
    parte = re.split(r"[T\s]", valor, maxsplit=1)[0]
    padrao = re.fullmatch(r"(\d{1,4})([./-])(\d{1,2})\2(\d{1,4})", parte)
    if not padrao:
        return (), None
    inicio, sep, _, fim = padrao.groups()
    if len(inicio) == 4:
        candidatos = ["%Y-%m-%d"]
    else:
        ano = "%Y" if len(fim) == 4 else "%y"
        candidatos = [f"%d-%m-{ano}", f"%m-%d-{ano}"]
    formatos = []
    ano_data = None
    for formato in candidatos:
        formato = formato.replace("-", sep)
        try:
            ano_data = datetime.strptime(parte, formato).year
        except ValueError:
            continue
        formatos.append(formato)
    return tuple(formatos), ano_data


def resumir_formatos(contagens):
    if not contagens:
        return []
    comuns = set.intersection(*(set(opcoes) for opcoes in contagens))
    return sorted(comuns or set().union(*contagens))


def numero(texto):
    try:
        valor = float(texto.replace(",", "."))
    except ValueError:
        return None
    return valor if math.isfinite(valor) else None


def inspecionar(arquivo, nome, encoding):
    linha = next((linha for linha in arquivo if linha.strip()), None)
    if linha is None:
        raise ValueError("CSV vazio")
    separador = detectar_separador(linha)
    colunas = next(csv.reader([linha], delimiter=separador or ";", strict=True))
    indices = {}
    avisos = []
    if separador is None:
        avisos.append("Separador indeterminado, cabeçalho com apenas uma coluna.")
    for i, coluna in enumerate(colunas):
        campo = normalizar(coluna)
        if campo in indices:
            avisos.append(f"Coluna ambígua {coluna!r}. Usada a primeira ocorrência.")
        else:
            indices[campo] = i

    datas = []
    formatos = Counter()
    anos = Counter()
    decimais = set()
    invalidos = Counter()
    limites = {c: {"min": None, "max": None} for c in ("latitude", "longitude") if c in indices}
    total = irregulares = 0
    leitor = csv.reader(arquivo, delimiter=separador or ";", strict=True)
    for registro in leitor:
        if not registro or (len(registro) == 1 and not registro[0].strip()):
            continue
        total += 1
        if len(registro) != len(colunas):
            irregulares += 1
            continue
        if "data_inversa" in indices:
            data = registro[indices["data_inversa"]].strip()
            if data:
                if len(datas) < 3 and data not in datas:
                    datas.append(data)
                opcoes, ano = interpretar_data(data)
                if opcoes:
                    formatos[opcoes] += 1
                    anos[ano] += 1
                else:
                    invalidos["data_inversa"] += 1
        if "km" in indices:
            km = registro[indices["km"]].strip()
            if km:
                if numero(km) is None:
                    invalidos["km"] += 1
                else:
                    decimais.update(c for c in ",." if c in km)
        for campo, faixa in limites.items():
            texto = registro[indices[campo]].strip()
            if not texto:
                continue
            valor = numero(texto)
            if valor is None:
                invalidos[campo] += 1
                continue
            if faixa["min"] is None or valor < faixa["min"]:
                faixa["min"] = valor
            if faixa["max"] is None or valor > faixa["max"]:
                faixa["max"] = valor

    anos_nome = set(re.findall(r"(?<!\d)20\d{2}(?!\d)", Path(nome).stem))
    ano_nome = int(next(iter(anos_nome))) if len(anos_nome) == 1 else None
    ano = ano_nome or (next(iter(anos)) if len(anos) == 1 else None)
    if len(anos) > 1 or (ano_nome and anos and ano_nome not in anos):
        avisos.append(f"Confira os anos observados em data_inversa: {sorted(anos)}.")
    if irregulares:
        avisos.append(f"{irregulares} registros com largura divergente contados apenas no total.")
    if invalidos:
        avisos.append(f"Valores não interpretados por campo: {dict(invalidos)}.")
    formatos_data = resumir_formatos(formatos)
    if len(formatos_data) > 1:
        avisos.append("Datas ambíguas ou com formatos mistos. Confira as amostras.")
    tipo = identificar_tipo(nome, indices.keys())
    if tipo == "indeterminado" or ano is None:
        avisos.append("Tipo ou ano sem evidência suficiente.")
    return {
        "arquivo": nome, "tipo": tipo, "ano": ano,
        "encoding": encoding, "separador": separador,
        "total_linhas": total, "linhas_irregulares": irregulares, "colunas": colunas,
        "data_inversa": {"amostra": datas, "formatos": formatos_data} if "data_inversa" in indices else None,
        "separador_decimal_km": sorted(decimais) if "km" in indices else None,
        "latitude": limites.get("latitude"), "longitude": limites.get("longitude"),
        "avisos": avisos,
    }


def perfilar(caminho, raiz=RAW):
    nome = caminho.relative_to(raiz).as_posix()
    with caminho.open("rb") as arquivo:
        bom = arquivo.read(3) == codecs.BOM_UTF8
    # UTF-8 com BOM precisa de utf-8-sig para não alterar o nome da primeira coluna.
    # Se um byte inválido aparecer no final do arquivo, repita a leitura completa.
    for encoding in ("utf-8-sig" if bom else "utf-8", "cp1252", "latin1"):
        try:
            with caminho.open("r", encoding=encoding, newline="") as arquivo:
                return inspecionar(arquivo, nome, encoding)
        except UnicodeDecodeError:
            if encoding == "latin1":
                raise


def comparar(perfis):
    grupos = defaultdict(lambda: defaultdict(list))
    for perfil in perfis:
        if perfil["ano"] and perfil["tipo"] != "indeterminado":
            grupos[perfil["tipo"]][perfil["ano"]].append(perfil)

    resumo = []
    for tipo, anos in sorted(grupos.items()):
        anterior = None
        for ano, arquivos in sorted(anos.items()):
            if len(arquivos) > 1:
                resumo.append(f"{tipo} {ano} — vários arquivos. Confira-os separadamente.")
                anterior = None
                continue
            atual = arquivos[0]
            if anterior:
                antes, depois = anterior["colunas"], atual["colunas"]
                diferencas = []
                for rotulo, campos in (
                    ("adicionadas", [c for c in depois if c not in antes]),
                    ("removidas", [c for c in antes if c not in depois]),
                ):
                    if campos:
                        diferencas.append(f"{rotulo} {campos!r}")
                if antes != depois and not diferencas:
                    diferencas.append("ordem ou repetição de colunas alterada")
                for chave in ("encoding", "separador", "separador_decimal_km", "data_inversa"):
                    a, b = anterior[chave], atual[chave]
                    if chave == "data_inversa":
                        a, b = (a or {}).get("formatos"), (b or {}).get("formatos")
                    if a != b:
                        diferencas.append(f"{chave} {a!r} para {b!r}")
                detalhe = " | ".join(diferencas) or "sem mudanças detectadas"
                resumo.append(f"{tipo} {anterior['ano']} para {ano} — {detalhe}")
            anterior = atual
    return resumo or ["Sem pares de anos comparáveis do mesmo tipo."]


def markdown(perfis, resumo, erros):
    linhas = [
        "# Inventário de CSVs da PRF", "",
        "Contagem de registros sem cabeçalho e linhas em branco. "
        "A codificação é a primeira compatível com o arquivo completo. "
        "CP1252 e Latin-1 podem ser indistinguíveis.", "",
        "## Diferenças por tipo entre anos disponíveis", "",
        *[f"- {item}" for item in resumo], "",
        "Atenção às quebras de 2015 (e-DAT) e 2017 (BR-Brasil para BAT). "
        "Cabeçalhos iguais não garantem categorias comparáveis.", "",
    ]
    for perfil in perfis:
        linhas.extend([
            f"## {perfil['arquivo']}", "",
            f"- Tipo e ano — {perfil['tipo']}, {perfil['ano'] or 'indeterminado'}",
            f"- Registros — {perfil['total_linhas']}",
            f"- Codificação — {perfil['encoding']}",
            f"- Separador — `{perfil['separador']!r}`",
            f"- Colunas originais — `{json.dumps(perfil['colunas'], ensure_ascii=False)}`",
        ])
        datas = perfil["data_inversa"]
        if datas is not None:
            linhas.append(f"- data_inversa — amostra {datas['amostra']}, formatos {datas['formatos']}")
        km = perfil["separador_decimal_km"]
        if km is not None:
            linhas.append(f"- Separador decimal de km — {km or 'nenhum observado'}")
        for campo in ("latitude", "longitude"):
            faixa = perfil[campo]
            if faixa is not None:
                linhas.append(f"- {campo} — mínimo {faixa['min']}, máximo {faixa['max']}")
        linhas.extend(f"- **Aviso** — {aviso}" for aviso in perfil["avisos"])
        linhas.append("")
    if erros:
        linhas.extend(["## Arquivos com erro", "", *[f"- {erro}" for erro in erros], ""])
    return "\n".join(linhas)


def main(raiz=RAW, saida=REPORTS):
    caminhos = sorted(p for p in raiz.rglob("*") if p.is_file() and p.suffix.lower() == ".csv")
    if not caminhos:
        print(f"Nenhum CSV. Extraia os arquivos da PRF em {raiz} ou em subpastas.")
        return 0

    perfis, erros = [], []
    for caminho in caminhos:
        try:
            perfil = perfilar(caminho, raiz)
        except (OSError, csv.Error, ValueError) as erro:
            erros.append(f"{caminho.relative_to(raiz)} — {erro}")
            print(erros[-1])
            continue
        perfis.append(perfil)
        print(f"{perfil['arquivo']} — {perfil['tipo']} {perfil['ano']}, "
              f"{perfil['total_linhas']} registros, {len(perfil['colunas'])} colunas")
        for aviso in perfil["avisos"]:
            print(f"  {aviso}")

    resumo = comparar(perfis)
    print(*resumo, sep="\n")
    saida.mkdir(parents=True, exist_ok=True)
    inventario = {"arquivos": perfis, "diferencas": resumo, "erros": erros}
    (saida / "raw_schema_inventory.json").write_text(
        json.dumps(inventario, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (saida / "raw_schema_inventory.md").write_text(markdown(perfis, resumo, erros), encoding="utf-8")
    return int(bool(erros))


if __name__ == "__main__":
    raise SystemExit(main())
