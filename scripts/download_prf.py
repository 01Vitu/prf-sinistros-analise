"""Baixe os CSVs anuais da PRF. Exemplo: python scripts/download_prf.py --dry-run."""

import argparse
import csv
import filecmp
import math
import re
import shutil
import stat
import sys
import tempfile
import time
import unicodedata
import zipfile
from email.message import Message
from html.parser import HTMLParser
from pathlib import Path, PureWindowsPath
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

import requests

FONTE = "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
TIPOS = ("ocorrencia", "pessoa", "causas_tipos")
AGENTE = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Safari/537.36"
BLOCO = 1024 * 1024


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return " ".join("".join(c for c in texto if not unicodedata.combining(c)).split())


class TabelaPRF(HTMLParser):
    """Associa cada link ao rótulo da própria linha, independentemente da ordem."""

    def __init__(self, base):
        super().__init__()
        self.base = base
        self.links = {}
        self.linha = None
        self.href = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.linha = []
            self.urls = []
            self.href = None
        elif self.linha is not None:
            if tag in ("td", "th", "br"):
                self.linha.append(" ")
            elif tag == "a":
                self.href = (dict(attrs).get("href") or "").strip()
                self.rotulo = []

    def handle_data(self, data):
        if self.linha is not None:
            self.linha.append(data)
            if self.href:
                self.rotulo.append(data)

    def handle_endtag(self, tag):
        if self.linha is None:
            return
        if tag == "a" and self.href:
            # Na página da PRF o "a" final de "planilha" às vezes fica fora do link.
            texto = normalizar("".join(self.rotulo)).replace(" ", "")
            if texto in ("baixarplanilha", "baixarplanilh") and not self.href.startswith("#"):
                url = urljoin(self.base, self.href)
                partes = urlsplit(url)
                if partes.scheme in ("http", "https") and partes.hostname:
                    self.urls.append(url)
            self.href = None
        elif tag == "tr":
            self.registrar(normalizar("".join(self.linha)))
            self.linha = None

    def registrar(self, texto):
        anos = set(re.findall(r"(?<!\d)(20\d{2})(?!\d)", texto))
        if len(anos) != 1 or not self.urls:
            return
        if "todas as causas e tipos" in texto:
            tipo = "causas_tipos"
        elif "agrupados por pessoa" in texto and "todas as causas" not in texto:
            tipo = "pessoa"
        elif "agrupados por ocorrencia" in texto and "pessoa" not in texto:
            tipo = "ocorrencia"
        else:
            return
        chave = tipo, int(anos.pop())
        for url in self.urls:
            if self.links.setdefault(chave, url) != url:
                raise ValueError(f"Links conflitantes para {tipo} {chave[1]} na página da PRF.")


def parse_links(html, base=FONTE):
    parser = TabelaPRF(base)
    parser.feed(html)
    parser.close()
    if not parser.links:
        raise ValueError("A página da PRF não contém as linhas e links 'Baixar planilha' "
                         "esperados. Verifique se o layout mudou ou se houve bloqueio.")
    return parser.links


def ler_anos(valores):
    anos = set()
    for item in ",".join(valores).split(","):
        intervalo = re.fullmatch(r"(\d{4})(?:\s*-\s*(\d{4}))?", item.strip())
        if not intervalo:
            raise ValueError("Use anos como 2017-2026 ou 2017,2020,2026.")
        inicio, fim = intervalo.groups()
        if fim and fim < inicio:
            raise ValueError("O ano final precisa ser igual ou posterior ao inicial.")
        anos.update(range(int(inicio), int(fim or inicio) + 1))
    return sorted(anos)


def argumentos(argv):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tipo", choices=TIPOS, default="ocorrencia")
    cli.add_argument("--anos", nargs="+", help="2007-2026 ou 2017,2020,2026")
    cli.add_argument("--dry-run", action="store_true", help="Consultar somente a página da PRF")
    cli.add_argument("--delay", type=float, default=3.0, help="Segundos entre downloads (3 por padrão)")
    cli.add_argument("--force", action="store_true", help="Baixar de novo sem substituir originais")
    cli.add_argument("--keep-zips", action="store_true", help="Guardar ZIPs em data/raw/_downloads")
    args = cli.parse_args(argv)
    if not math.isfinite(args.delay) or args.delay < 0:
        cli.error("--delay deve ser um número finito não negativo.")
    padrao = "2017-2026" if args.tipo == "causas_tipos" else "2007-2026"
    try:
        args.anos = ler_anos(args.anos or [padrao])
    except ValueError as erro:
        cli.error(str(erro))
    return args


def consultar_http(url, arquivo=None):
    """Leia a página ou grave o corpo em um arquivo temporário, repetindo falhas de rede."""
    for tentativa in range(3):
        try:
            with requests.get(url, headers={"User-Agent": AGENTE}, stream=True,
                              timeout=(15, 120)) as resposta:
                resposta.raise_for_status()
                if arquivo is None:
                    html = resposta.content.decode("utf-8-sig", errors="replace")
                    return parse_links(html, resposta.url)
                with arquivo.open("wb") as saida:
                    for parte in resposta.iter_content(BLOCO):
                        saida.write(parte)
                cabecalho = Message()
                cabecalho["Content-Disposition"] = resposta.headers.get("Content-Disposition", "")
                return cabecalho.get_filename() or unquote(urlsplit(resposta.url).path.split("/")[-1])
        except requests.RequestException:
            if tentativa == 2:
                raise
            time.sleep(2 ** tentativa)


def baixar(url, arquivo):
    partes = urlsplit(url)
    if partes.hostname not in ("drive.google.com", "docs.google.com"):
        return consultar_http(url, arquivo)
    try:
        import gdown
    except ImportError as erro:
        raise RuntimeError("Google Drive requer gdown. Na .venv, execute pip install gdown.") from erro
    match = re.search(r"/d/([A-Za-z0-9_-]+)(?:/|$)", partes.path)
    codigo = match[1] if match else parse_qs(partes.query).get("id", [""])[0]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", codigo):
        raise ValueError("Não foi possível identificar o arquivo do Google Drive.")
    if not gdown.download(id=codigo, output=str(arquivo), quiet=True, use_cookies=False):
        raise RuntimeError("O Google Drive não entregou o arquivo. Verifique a cota e o acesso.")
    return ""


def pasta_segura(nome):
    if nome not in (*TIPOS, "_downloads") or (RAW / nome).resolve() != RAW / nome:
        raise ValueError(f"Pasta de destino insegura: {nome}")
    pasta = RAW / nome
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def destino_seguro(pasta, nome):
    """Valida também caminhos Windows em sistemas POSIX e achata subpastas do ZIP."""
    caminho = PureWindowsPath(nome)
    if (caminho.anchor or ".." in caminho.parts or caminho.is_reserved()
            or re.search(r'[\x00-\x1f<>:"|?*]', nome) or not caminho.name
            or caminho.suffix.lower() != ".csv"):
        raise ValueError(f"Nome de CSV inseguro ou inválido: {nome!r}")
    destino = pasta / caminho.name
    if destino.is_symlink() or destino.resolve().parent != pasta.resolve():
        raise ValueError(f"Destino fora da pasta permitida: {nome!r}")
    return destino


def validar_csv(arquivo):
    """Confere o CSV e retorna o ano observado quando houver data_inversa."""
    with arquivo.open("rb") as entrada:
        amostra = entrada.read(8192).removeprefix(b"\xef\xbb\xbf").lstrip()
    if amostra.startswith((b"Rar!\x1a\x07", b"7z\xbc\xaf\x27\x1c")):
        raise ValueError("Arquivo RAR/7z requer download e extração manual com ferramenta externa.")
    if amostra.startswith(b"<"):
        raise ValueError("O servidor devolveu HTML/XML. Verifique login, cota ou bloqueio.")
    if not amostra or amostra.startswith((b"PK", b"%PDF")) or b"\0" in amostra:
        raise ValueError("Arquivo vazio, binário ou ZIP corrompido.")
    # Latin-1 preserva todos os bytes para reconhecer a estrutura ASCII de delimitadores.
    # A identificação do encoding e o inventário das colunas cabem a src/profile_raw.py.
    with arquivo.open(encoding="latin1", newline="") as entrada:
        linha = next((s for s in entrada if s.strip()), "").removeprefix("\xef\xbb\xbf")
        if not linha:
            raise ValueError("CSV sem cabeçalho.")
        separador = max(";,|\t", key=lambda sep: len(next(csv.reader([linha], delimiter=sep))))
        colunas = next(csv.reader([linha], delimiter=separador, strict=True))
        if len(colunas) < 2 or not any(c.isalpha() for c in linha):
            raise ValueError("Cabeçalho CSV não reconhecido.")
        indice_data = next((i for i, c in enumerate(colunas)
                            if c.strip().casefold() == "data_inversa"), None)
        ano = None
        dados = False
        for registro in csv.reader(entrada, delimiter=separador, strict=True):
            if not registro or (len(registro) == 1 and not registro[0].strip()):
                continue
            if len(registro) != len(colunas) or any("\0" in campo for campo in registro):
                raise ValueError("CSV corrompido ou com número de campos inconsistente.")
            if any(campo.strip() for campo in registro):
                dados = True
            if indice_data is not None and ano is None:
                match = re.search(r"(?<!\d)20\d{2}(?!\d)", registro[indice_data])
                if match:
                    ano = int(match[0])
        if not dados:
            raise ValueError("CSV sem registros.")
        return ano


def existente(pasta, ano):
    for arquivo in pasta.iterdir():
        if arquivo.suffix.lower() != ".csv" or not arquivo.is_file() or arquivo.is_symlink():
            continue
        anos_nome = set(re.findall(r"(?<!\d)20\d{2}(?!\d)", arquivo.stem))
        if anos_nome and str(ano) not in anos_nome:
            continue
        try:
            ano_data = validar_csv(arquivo)
        except (OSError, ValueError, csv.Error):
            continue
        if ano_data == ano or (ano_data is None and anos_nome == {str(ano)}):
            return arquivo
    return None


def publicar(origem, destino):
    """O modo exclusivo protege originais mesmo se dois processos baixarem juntos."""
    candidato = destino
    indice = 1
    while True:
        try:
            saida = candidato.open("xb")
        except FileExistsError:
            if (not candidato.is_symlink() and candidato.is_file()
                    and filecmp.cmp(origem, candidato, shallow=False)):
                return candidato, False
            indice += 1
            candidato = destino.with_name(f"{destino.stem} ({indice}){destino.suffix}")
            continue
        try:
            with saida, origem.open("rb") as entrada:
                shutil.copyfileobj(entrada, saida, BLOCO)
        except BaseException:
            candidato.unlink(missing_ok=True)
            raise
        return candidato, True


def processar(arquivo, nome, pasta, tipo, ano, manter):
    # Validar o lote inteiro antes de publicar qualquer CSV. A leitura até o fim
    # de cada membro também verifica o CRC pelo próprio zipfile.
    lote = []
    if zipfile.is_zipfile(arquivo):
        with zipfile.ZipFile(arquivo) as pacote:
            for item in pacote.infolist():
                if item.is_dir() or not item.filename.lower().endswith(".csv"):
                    continue
                if stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError("Link simbólico não permitido no ZIP.")
                destino = destino_seguro(pasta, item.orig_filename)
                temporario = arquivo.parent / f"{len(lote)}.part"
                with pacote.open(item) as origem, temporario.open("xb") as saida:
                    shutil.copyfileobj(origem, saida, BLOCO)
                validar_csv(temporario)
                lote.append((temporario, destino))
        if not lote:
            raise ValueError("ZIP sem arquivos CSV.")
        if manter:
            lote.append((arquivo, pasta_segura("_downloads") / f"{tipo}_{ano}.zip"))
    else:
        validar_csv(arquivo)
        if not nome.lower().endswith(".csv") or str(ano) not in nome:
            nome = f"{tipo}_{ano}.csv"
        lote.append((arquivo, destino_seguro(pasta, nome)))

    criados, nomes = [], []
    try:
        for origem, destino in lote:
            final, novo = publicar(origem, destino)
            if novo:
                criados.append(final)
            nomes.append(final.name if novo else f"{final.name} (idêntico, preservado)")
    except BaseException:
        for novo in criados:
            novo.unlink(missing_ok=True)
        raise
    return ", ".join(nomes)


def relatorio(resultados):
    print(f"\n{'ANO':<6}{'STATUS':<10}DETALHES")
    falhas = []
    for ano, status, detalhe, url in resultados:
        print(f"{ano:<6}{status:<10}{detalhe}")
        if status == "FALHOU":
            print(f"      Download manual: {url}")
            falhas.append(f"{ano} | {detalhe} | {url}")
    if not falhas:
        return 0
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", delete=False,
                                         dir=pasta_segura("_downloads"),
                                         prefix="download_prf_", suffix=".log") as log:
            log.write("\n".join(falhas) + "\n")
            print(f"Log: {log.name}", file=sys.stderr)
    except (OSError, ValueError) as erro:
        print(f"Falha ao gravar o log: {erro}", file=sys.stderr)
    return 1


def main(argv=None):
    args = argumentos(argv)
    try:
        links = consultar_http(FONTE)
    except (requests.RequestException, ValueError) as erro:
        motivo = f"Falha na consulta à PRF: {erro}"
        return relatorio([(ano, "FALHOU", motivo, FONTE) for ano in args.anos])

    resultados = []
    iniciou = False
    for ano in args.anos:
        url = links.get((args.tipo, ano))
        if not url:
            motivo = f"Link de {args.tipo} ausente. Confira o ano ou o layout da página da PRF."
            resultados.append((ano, "FALHOU", motivo, FONTE))
            continue
        if args.dry_run:
            resultados.append((ano, "PULADO", url, url))
            continue
        try:
            pasta = pasta_segura(args.tipo)
            anterior = None if args.force else existente(pasta, ano)
            if anterior:
                resultados.append((ano, "PULADO", anterior.name, url))
                continue
            if iniciou:
                time.sleep(args.delay)
            iniciou = True
            print(f"Baixando {args.tipo} {ano}...", flush=True)
            with tempfile.TemporaryDirectory(dir=pasta, prefix=".prf-") as tmp:
                arquivo = Path(tmp) / "download.part"
                nome = baixar(url, arquivo)
                detalhe = processar(arquivo, nome, pasta, args.tipo, ano, args.keep_zips)
            resultados.append((ano, "BAIXADO", detalhe, url))
        except Exception as erro:
            # gdown e os codecs de compactação podem lançar exceções próprias.
            resultados.append((ano, "FALHOU", " ".join(str(erro).split()) or type(erro).__name__, url))
    return relatorio(resultados)


if __name__ == "__main__":
    raise SystemExit(main())
