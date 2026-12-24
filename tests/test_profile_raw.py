import json

import pytest

from src.profile_raw import main, perfilar


def test_inventario_e_comparacao(tmp_path):
    raw = tmp_path / "raw"
    pasta = raw / "ocorrencia"
    pasta.mkdir(parents=True)
    saida = tmp_path / "reports"
    (pasta / "datatran2016.CSV").write_text(
        'id;DATA_INVERSA;Km;Município\n1;01/02/2016;2;São Paulo\n2;29/02/2016;7,1;"A;B"\n',
        encoding="cp1252",
    )
    (pasta / "datatran2017.csv").write_text(
        'id;DATA_INVERSA;Km;latitude;longitude\n'
        '1;2017-02-28;4.32;-23,1;-46.45\n\n2;2017-03-01;0;2.9;-51,2\n'
        '3;2017-03-01;3;NA;\n4;incompleto\n',
        encoding="utf-8-sig",
    )
    assert main(raw, saida) == 0
    dados = json.loads((saida / "raw_schema_inventory.json").read_bytes())
    antigo, atual = dados["arquivos"]
    assert antigo["encoding"] == "cp1252"
    assert antigo["separador"] == ";"
    assert antigo["colunas"] == ["id", "DATA_INVERSA", "Km", "Município"]
    assert antigo["data_inversa"]["formatos"] == ["%d/%m/%Y"]
    assert antigo["separador_decimal_km"] == [","]
    assert antigo["latitude"] is None
    assert atual["encoding"] == "utf-8-sig"
    assert atual["colunas"][0] == "id"
    assert atual["data_inversa"]["formatos"] == ["%Y-%m-%d"]
    assert atual["total_linhas"] == 4 and atual["linhas_irregulares"] == 1
    assert atual["separador_decimal_km"] == ["."]
    assert atual["latitude"] == {"min": -23.1, "max": 2.9}
    assert atual["longitude"] == {"min": -51.2, "max": -46.45}
    resumo = dados["diferencas"][0]
    assert "ocorrencia 2016 para 2017" in resumo and "removidas ['Município']" in resumo
    assert resumo in (saida / "raw_schema_inventory.md").read_text(encoding="utf-8")


@pytest.mark.parametrize(("nome", "campo", "tipo"), [
    ("acidentes2024.csv", "pesid", "pessoa"),
    ("pessoa.csv", "ordem_tipo_acidente", "causas_tipos"),
    ("acidentes2024_todas_causas_tipos.csv", "tipo_envolvido", "causas_tipos"),
    ("arquivo.csv", "pessoas", "ocorrencia"),
    ("arquivo.csv", "campo", "indeterminado"),
])
def test_tipo_ano_e_ambiguidade(tmp_path, nome, campo, tipo):
    p = tmp_path / nome
    p.write_text(f'data_inversa,{campo},km\n01/02/2024,"a\nb","10,2"\n', encoding="utf-8")
    perfil = perfilar(p, tmp_path)
    assert perfil["tipo"] == tipo
    assert perfil["ano"] == 2024
    assert perfil["encoding"] == "utf-8"
    assert perfil["total_linhas"] == 1
    assert perfil["separador"] == ","
    assert len(perfil["data_inversa"]["formatos"]) == 2


def test_erro_isolado_e_latin1(tmp_path):
    saida = tmp_path / "reports"
    assert main(tmp_path, saida) == 0
    assert not saida.exists()
    (tmp_path / "vazio.csv").touch()
    (tmp_path / "datatran2023.csv").write_bytes(b"id|texto\n1|\x81\n")
    assert main(tmp_path, saida) == 1
    dados = json.loads((saida / "raw_schema_inventory.json").read_bytes())
    assert len(dados["erros"]) == 1
    assert dados["arquivos"][0]["encoding"] == "latin1"
    assert dados["arquivos"][0]["separador"] == "|"
