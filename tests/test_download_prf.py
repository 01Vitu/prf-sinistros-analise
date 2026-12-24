import sys
import zipfile
from unittest.mock import Mock

import pytest
import requests

from scripts import download_prf as prf

CSV = b"id;data_inversa\n1;2025-01-02\n"
HTML = b"\xef\xbb\xbf  <!DOCTYPE html><html>Quota;login\n1;2</html>"


def test_tres_recortes_e_links_relativos():
    pagina = """
    <table>
      <tr><td>2025 Agrupados por <b>ocorrência</b></td>
          <td><a href="/info">Detalhes</a><a href="/o">Baixar planilha</a></td></tr>
      <tr><td>2025 Agrupados&nbsp;por pessoa</td>
          <td><a href="p">Baixar <span>planilha</span></a></td></tr>
      <tr><td>2025 Agrupados por pessoa - Todas as causas e tipos de acidentes</td>
          <td><a href="https://drive.google.com/open?id=abc">Baixar planilh</a>a</td></tr>
      <tr><td>Multas 2025</td><td><a href="/m">Baixar planilha</a></td></tr>
    </table>"""
    assert prf.parse_links(pagina, "https://exemplo.org/dados/") == {
        ("ocorrencia", 2025): "https://exemplo.org/o",
        ("pessoa", 2025): "https://exemplo.org/dados/p",
        ("causas_tipos", 2025): "https://drive.google.com/open?id=abc",
    }
    with pytest.raises(ValueError, match="layout"):
        prf.parse_links("<html>acesso bloqueado</html>")


@pytest.mark.parametrize("nome", ["../fora.csv", r"sub\..\fora.csv", "/fora.csv",
                                  r"C:\fora.csv", "dados.csv:fora.csv", "NUL.csv"])
def test_destino_seguro(tmp_path, nome):
    with pytest.raises(ValueError):
        prf.destino_seguro(tmp_path, nome)
    assert prf.destino_seguro(tmp_path, "pasta/base.CSV") == tmp_path / "base.CSV"


@pytest.mark.parametrize("corpo", [HTML, b"PK\x03\x04quebrado", b"Rar!\x1a\x07", b"7z\xbc\xaf\x27\x1c",
                                   b"id;uf\n", b"id;uf\n1;SP\n2", b""])
def test_resposta_invalida(tmp_path, corpo):
    arquivo = tmp_path / "resposta"
    arquivo.write_bytes(corpo)
    with pytest.raises(ValueError):
        prf.processar(arquivo, "base.csv", tmp_path, "ocorrencia", 2025, False)
    assert not list(tmp_path.glob("*.csv"))


def test_zip_nao_publica_lote_parcial(tmp_path):
    arquivo = tmp_path / "resposta"
    with zipfile.ZipFile(arquivo, "w") as pacote:
        pacote.writestr("sub/base.csv", CSV)
        pacote.writestr("../fora.csv", CSV)
    with pytest.raises(ValueError):
        prf.processar(arquivo, "", tmp_path, "ocorrencia", 2025, False)
    assert not (tmp_path / "base.csv").exists()


def test_cli_zip_force_e_pulado(tmp_path, monkeypatch):
    monkeypatch.setattr(prf, "RAW", tmp_path)
    monkeypatch.setattr(prf, "consultar_http", lambda _: {("ocorrencia", 2025): "https://site/zip"})
    pasta = tmp_path / "ocorrencia"
    pasta.mkdir()
    anterior = pasta / "datatran2025.csv"
    anterior.write_bytes(CSV)

    def baixar(url, arquivo):
        with zipfile.ZipFile(arquivo, "w") as pacote:
            pacote.writestr("sub/datatran2025.csv", CSV + b"2;2025-02-01\n")
        return ""

    download = Mock(side_effect=baixar)
    monkeypatch.setattr(prf, "baixar", download)
    assert prf.main(["--anos", "2025"]) == 0
    download.assert_not_called()
    assert prf.main(["--anos", "2025", "--force", "--keep-zips"]) == 0
    assert anterior.read_bytes() == CSV
    assert (pasta / "datatran2025 (2).csv").read_bytes().startswith(CSV)
    assert zipfile.is_zipfile(tmp_path / "_downloads/ocorrencia_2025.zip")


def test_cli_html_registra_falha_e_continua(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(prf, "RAW", tmp_path)
    links = {("pessoa", ano): f"https://site/{ano}" for ano in (2024, 2025)}
    monkeypatch.setattr(prf, "consultar_http", lambda _: links)

    def baixar(url, arquivo):
        arquivo.write_bytes(HTML if url.endswith("2024") else CSV)
        return ""

    monkeypatch.setattr(prf, "baixar", baixar)
    assert prf.main(["--tipo", "pessoa", "--anos", "2024-2025", "--delay", "0"]) == 1
    assert "https://site/2024" in capsys.readouterr().out
    assert "HTML" in next((tmp_path / "_downloads").glob("*.log")).read_text(encoding="utf-8")
    assert [p.name for p in (tmp_path / "pessoa").iterdir()] == ["pessoa_2025.csv"]


def test_drive_por_id_e_retry_http(tmp_path, monkeypatch):
    gdown = Mock()
    monkeypatch.setitem(sys.modules, "gdown", gdown)
    arquivo = tmp_path / "dados.part"
    prf.baixar("https://drive.google.com/file/d/abc-12/view?usp=sharing/download", arquivo)
    assert gdown.download.call_args.kwargs["id"] == "abc-12"
    pausa = Mock()
    monkeypatch.setattr(prf.time, "sleep", pausa)
    get = Mock(side_effect=requests.Timeout())
    monkeypatch.setattr(prf.requests, "get", get)
    with pytest.raises(requests.Timeout):
        prf.baixar("https://exemplo.org/arquivo", arquivo)
    assert get.call_count == 3 and pausa.call_count == 2


def test_csv_sem_ano_no_nome(tmp_path):
    arquivo = tmp_path / "datatran.csv"
    arquivo.write_bytes(b'\xef\xbb\xbf"data_inversa";"id"\n31/12/2025;1\n')
    assert prf.existente(tmp_path, 2025) == arquivo
    assert prf.existente(tmp_path, 2024) is None


def test_dry_run_e_layout_inesperado(tmp_path, monkeypatch):
    monkeypatch.setattr(prf, "RAW", tmp_path)
    consulta = Mock(return_value={("causas_tipos", ano): f"https://site/{ano}"
                                  for ano in range(2017, 2027)})
    monkeypatch.setattr(prf, "consultar_http", consulta)
    baixar = Mock()
    monkeypatch.setattr(prf, "baixar", baixar)
    assert prf.main(["--tipo", "causas_tipos", "--dry-run"]) == 0
    baixar.assert_not_called()
    assert not list(tmp_path.iterdir())
    consulta.side_effect = ValueError("layout inesperado")
    assert prf.main(["--anos", "2020,2022", "--dry-run"]) == 1
    log = next((tmp_path / "_downloads").glob("*.log")).read_text(encoding="utf-8")
    assert "layout inesperado" in log and "2020" in log and "2022" in log
