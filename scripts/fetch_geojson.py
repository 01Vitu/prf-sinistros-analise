"""Obtenha e valide a malha do IBGE uma vez, fora do dashboard."""

import argparse
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from src.geo_dim import UFS

DESTINO = ROOT / "data" / "artifacts" / "br_ufs.geojson"
URL = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
    "?intrarregiao=UF&formato=application/vnd.geo+json"
)
CODIGOS = {uf.cod_ibge for uf in UFS}


def validar_geometria(geometria):
    if not isinstance(geometria, dict) or geometria.get("type") not in ("Polygon", "MultiPolygon"):
        raise ValueError("Esperado Polygon ou MultiPolygon")
    poligonos = geometria.get("coordinates")
    if geometria["type"] == "Polygon":
        poligonos = [poligonos]
    if not isinstance(poligonos, list) or not poligonos:
        raise ValueError("Geometria vazia")
    for poligono in poligonos:
        if not isinstance(poligono, list) or not poligono:
            raise ValueError("Polígono vazio")
        for anel in poligono:
            if not isinstance(anel, list) or len(anel) < 4 or anel[0] != anel[-1]:
                raise ValueError("Anel inválido ou aberto")
            for ponto in anel:
                if (not isinstance(ponto, list) or len(ponto) < 2
                        or any(type(n) not in (int, float) for n in ponto)
                        or not -180 <= ponto[0] <= 180 or not -90 <= ponto[1] <= 90):
                    raise ValueError("Coordenadas inválidas")


def validar(malha):
    """Encontre a propriedade real que corresponde, sem repetições, às 27 UFs."""
    if not isinstance(malha, dict) or malha.get("type") != "FeatureCollection":
        raise ValueError("A resposta não é uma FeatureCollection")
    features = malha.get("features")
    if not isinstance(features, list) or len(features) != 27:
        raise ValueError("Esperadas exatamente 27 features")
    for item in features:
        if (not isinstance(item, dict) or item.get("type") != "Feature"
                or not isinstance(item.get("properties"), dict)):
            raise ValueError("Feature ou properties inválida")
        validar_geometria(item.get("geometry"))
    for chave in features[0]["properties"]:
        if {str(f["properties"].get(chave)) for f in features} == CODIGOS:
            return chave
    raise ValueError("Nenhuma propriedade corresponde aos 27 códigos IBGE únicos")


def baixar():
    for sufixo in ("&qualidade=minima", "", "&qualidade=intermediaria"):
        url = URL + sufixo
        try:
            print(f"Consultando {url}")
            resposta = requests.get(url, timeout=(10, 60))
            resposta.raise_for_status()
            malha = json.loads(resposta.content)
            return malha, validar(malha)
        except (requests.RequestException, ValueError) as erro:
            print(f"Falha na consulta ao IBGE: {erro}", file=sys.stderr)
    raise RuntimeError("Sem resposta válida. Use --local CAMINHO com uma cópia GeoJSON do IBGE.")


def preparar(destino, local=None):
    if local is None and destino.is_file():
        try:
            malha = json.loads(destino.read_bytes())
            return malha, validar(malha)
        except ValueError as erro:
            print(f"Malha local inválida: {erro}. Tentando recuperá-la.", file=sys.stderr)

    if local is None:
        malha, chave = baixar()
    else:
        malha = json.loads(local.read_bytes())
        chave = validar(malha)

    dados = json.dumps(malha, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporario = destino.with_suffix(".geojson.tmp")
    temporario.write_text(dados, encoding="utf-8")
    temporario.replace(destino)
    return malha, chave


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Importar uma cópia offline da malha do IBGE")
    args = parser.parse_args()
    try:
        malha, chave = preparar(DESTINO, args.local)
    except (RuntimeError, OSError, ValueError) as erro:
        parser.exit(1, f"Erro: {erro}\n")

    tamanho = DESTINO.stat().st_size
    print(f'{DESTINO} ({tamanho:,} bytes)')
    print('features[0]["properties"] =', malha["features"][0]["properties"])
    print(f"Chave IBGE: {chave!r} | featureidkey='properties.{chave}'")
    print("27 features validadas, uma para cada UF de src/geo_dim.py.")
    if tamanho >= 2_000_000:
        print("Aviso: a malha excede a meta de tamanho (< 2 MB).", file=sys.stderr)


if __name__ == "__main__":
    main()
