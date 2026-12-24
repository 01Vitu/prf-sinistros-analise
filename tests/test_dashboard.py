"""Smoke tests do painel utilizando somente os agregados publicados."""

import json
import re
import warnings
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture
def painel(caplog, capsys):
    # No Streamlit 1.69 o caminho relativo é resolvido a partir do teste.
    app = Path(__file__).resolve().parents[1] / "app.py"
    with warnings.catch_warnings(record=True) as avisos:
        warnings.simplefilter("always", DeprecationWarning)
        warnings.simplefilter("always", FutureWarning)
        at = AppTest.from_file(str(app), default_timeout=20).run()
        verificar(at)
        yield at
    obsoletos = [str(w.message) for w in avisos
                 if issubclass(w.category, (DeprecationWarning, FutureWarning))]
    assert not obsoletos
    logs = capsys.readouterr()
    assert not re.search("deprecat", caplog.text + logs.err + logs.out, re.IGNORECASE)


def verificar(at):
    assert not at.exception, [e.message for e in at.exception]
    assert not at.warning, [a.value for a in at.warning]
    for plot in at.get("plotly_chart"):
        assert not re.search(r"https?://", plot.proto.spec)
        layout = json.loads(plot.proto.spec)["layout"]
        if "map" in layout:
            estilo = layout["map"]["style"]
            assert estilo["sources"]["ufs"]["type"] == "geojson"
            assert len(estilo["sources"]["ufs"]["data"]["features"]) == 27


def test_filtros_macro_e_navegacao(painel):
    at = painel
    assert at.title[0].value == "Visão Macro & Brasil"
    assert at.metric[0].value == "2.194.913"
    assert at.metric[-1].value == "-0,92%"
    mapa = json.loads(at.get("plotly_chart")[1].proto.spec)
    assert mapa["data"][0]["featureidkey"] == "properties.codarea"
    assert len(mapa["data"][0]["locations"]) == 27
    verificar(at.toggle(key="parcial").set_value(True).run())
    assert at.metric[0].value == "2.262.302"
    assert at.metric[-1].value == "-0,92%"
    assert len(json.loads(at.get("plotly_chart")[0].proto.spec)["data"]) == 3
    verificar(at.multiselect(key="regioes").select("Sul").run())
    assert at.multiselect(key="ufs").options == ["PR", "RS", "SC"]
    verificar(at.multiselect(key="ufs").select("PR").run())
    assert at.metric[0].value == "234.891"
    pr = json.loads(at.get("plotly_chart")[1].proto.spec)
    assert pr["data"][0]["locations"] == ["41"]
    assert pr["layout"]["map"]["zoom"] > mapa["layout"]["map"]["zoom"]
    verificar(at.multiselect(key="pistas").select("Simples").run())
    assert any("filtro de pista" in x.value for x in at.caption)
    for arquivo, titulo in [
        ("02_hotspots_br", "Hotspots BR/km"),
        ("03_severidade_fatores", "Severidade & Estatística"),
        ("04_qualidade_metodologia", "Qualidade & Metodologia"),
        ("01_visao_macro", "Visão Macro & Brasil"),
    ]:
        verificar(at.switch_page(f"app_pages/{arquivo}.py").run())
        assert at.title[0].value == titulo
        assert at.multiselect(key="ufs").value == ["PR"]
        assert at.multiselect(key="pistas").value == ["Simples"]
        assert at.toggle(key="parcial").value
        if arquivo.startswith("03"):
            assert at.metric[4].value == "632.713"
            verificar(at.segmented_control[0].set_value("Letalidade").run())
        if arquivo.startswith("04"):
            assert len(at.dataframe[0].value) == 8
    verificar(at.multiselect(key="regioes").set_value(["Sudeste"]).run())
    assert at.multiselect(key="ufs").value == []
    verificar(at.button[0].click().run())
    assert at.metric[0].value == "2.194.913"


def test_anos_fechados_e_hotspots(painel):
    at = painel
    verificar(at.slider(key="anos").set_value((2024, 2025)).run())
    assert at.metric[0].value == "145.731"
    verificar(at.segmented_control[0].set_value("Apenas com vítimas").run())
    verificar(at.switch_page("app_pages/02_hotspots_br.py").run())
    assert at.metric[0].value == "4.195"
    assert at.slider(key="corte_10").value == 20
    assert at.slider(key="limite_mapa").value == 200
    assert at.get("download_button")
    verificar(at.segmented_control(key="largura_km").set_value(20).run())
    assert at.slider(key="corte_20").value == 30
    assert at.metric[0].value == "2.363"
    verificar(at.selectbox[0].select("Top N por UF").run())
    verificar(at.slider(key="corte_20").set_value(100).run())
    verificar(at.selectbox[1].select("101").run())
    assert at.dataframe[0].value["trecho"].str.startswith("BR-101").all()
    assert at.dataframe[0].value["ocorrencias"].min() >= 100
    assert len(at.get("plotly_chart")) == 2
