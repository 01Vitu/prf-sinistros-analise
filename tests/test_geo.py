import json
from collections import Counter
from unittest.mock import Mock

import pytest
import requests

from scripts import fetch_geojson as geo
from src.geo_dim import UFS


def test_malha_publicada_e_dimensao():
    assert len(UFS) == len({uf.uf for uf in UFS}) == len({uf.cod_ibge for uf in UFS}) == 27
    assert all(len(uf.cod_ibge) == 2 and uf.cod_ibge.isdigit() for uf in UFS)
    assert Counter(uf.regiao for uf in UFS) == {
        "Norte": 7, "Nordeste": 9, "Sudeste": 4, "Centro-Oeste": 4, "Sul": 3,
    }
    assert geo.DESTINO.stat().st_size < 2_000_000
    malha = json.loads(geo.DESTINO.read_bytes())
    assert geo.validar(malha) == "codarea"
    assert {f["properties"]["codarea"] for f in malha["features"]} == geo.CODIGOS


def test_rejeita_duplicatas_e_geometria_invalida():
    malha = json.loads(geo.DESTINO.read_bytes())
    malha["features"][0]["properties"] = malha["features"][1]["properties"]
    with pytest.raises(ValueError, match="códigos"):
        geo.validar(malha)
    malha["features"][0]["geometry"]["coordinates"] = []
    with pytest.raises(ValueError, match="vazio"):
        geo.validar(malha)


def test_fallback_e_cache(tmp_path, monkeypatch):
    destino = tmp_path / "br_ufs.geojson"
    get = Mock(side_effect=[
        requests.Timeout(), Mock(content=b"<html>erro</html>"),
        Mock(content=geo.DESTINO.read_bytes()),
    ])
    monkeypatch.setattr(geo.requests, "get", get)
    assert geo.preparar(destino)[1] == "codarea"
    assert [chamada.args[0] for chamada in get.call_args_list] == [
        geo.URL + "&qualidade=minima", geo.URL, geo.URL + "&qualidade=intermediaria"
    ]
    get.reset_mock()
    assert geo.preparar(destino)[1] == "codarea"
    destino_offline = tmp_path / "offline.geojson"
    geo.preparar(destino_offline, local=destino)
    get.assert_not_called()
    assert destino_offline.read_bytes() == destino.read_bytes()
    invalido = tmp_path / "erro.json"
    invalido.write_text("{}")
    with pytest.raises(ValueError):
        geo.preparar(destino, local=invalido)
    assert destino_offline.read_bytes() == destino.read_bytes()
