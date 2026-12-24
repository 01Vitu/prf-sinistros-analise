"""Gerar as quatro figuras do README com os artefatos locais da PRF."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, NullLocator

ROOT = Path(__file__).resolve().parents[1]
DADOS = ROOT / "data/artifacts"
SAIDA = ROOT / "reports/figures"
DPI = 180
AZUL, VERDE, COBRE = "#075B68", "#14877F", "#B54A23"
TINTA, CINZA, LINHA = "#142F3D", "#48616C", "#DCE7E9"
CLARO = "#EDF6F5"


def numero(valor, casas=0):
    return f"{valor:,.{casas}f}".translate(str.maketrans(".,", ",."))


def ler(nome):
    return pd.read_parquet(DADOS / f"{nome}.parquet")


def moldura(indice, tema, titulo, subtitulo, rodape):
    fig = plt.figure(figsize=(12, 6.7), facecolor="white")
    fig.text(.054, .937, f"PRF    /    {tema.upper()}", color=AZUL, size=10, weight="bold")
    fig.text(.948, .937, f"0{indice}   /   04", ha="right", color=CINZA, size=10)
    fig.text(.052, .861, titulo, size=19, color=TINTA, weight="bold")
    fig.text(.054, .807, subtitulo, size=11, color=CINZA)
    fig.add_artist(Line2D([.054, .947], [.091, .091], transform=fig.transFigure, color=LINHA, lw=1))
    fig.text(.054, .04, rodape, color=CINZA, size=9.6)
    return fig


def eixo(fig, posicao, grade="y"):
    ax = fig.add_axes(posicao)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=7, colors=CINZA, labelsize=10)
    ax.set_axisbelow(True)
    if grade:
        ax.grid(axis=grade, color=LINHA, lw=.75)
    return ax


def salvar(fig, nome):
    arquivo = SAIDA / f"{nome}.png"
    fig.savefig(arquivo, dpi=DPI, facecolor="white")
    plt.close(fig)
    print(f"{arquivo.name:<42} {numero(arquivo.stat().st_size):>10} bytes")


def historico():
    df = ler("serie_anual_nacional").query("eh_ano_completo").sort_values("ano")
    fig = moldura(1, "Série histórica", "O volume registrado muda com a cobertura da PRF",
                  "Brasil  ·  2007–2025  ·  Somente anos fechados. O ano parcial de 2026 está fora da série.",
                  "Fonte  PRF  ·  O e-DAT altera a cobertura de sinistros sem vítimas. Em 2017, o BAT substitui o BR-Brasil.")
    superior = eixo(fig, [.132, .447, .735, .258])
    inferior = eixo(fig, [.132, .181, .735, .161])
    for ax in [superior, inferior]:
        ax.set_xlim(df.ano.min(), df.ano.max())
        ax.yaxis.set_major_formatter(FuncFormatter(lambda y, _: numero(y)))
        for ano in (2015, 2017):
            ax.axvline(ano, color="#7A9499", lw=1.05, ls=(0, (3, 3)))
    for ano, nome in [(2015, "e-DAT"), (2017, "BAT")]:
        superior.text(ano, 1.07, f"{ano}\n{nome}", transform=superior.get_xaxis_transform(),
                      ha="center", size=9, color=CINZA, weight="bold")
    for ax, campo, cor, nome in [(superior, "ocorrencias", AZUL, "Todos os sinistros"),
                                (superior, "com_vitima", VERDE, "Apenas com vítimas"),
                                (inferior, "mortos", COBRE, "Mortos")]:
        ax.plot(df.ano, df[campo], lw=2.6, color=cor, marker="o", ms=4.7, label=nome, clip_on=False)
        ax.annotate(numero(df[campo].iloc[-1]), (df.ano.iloc[-1], df[campo].iloc[-1]),
                    xytext=(9, {"ocorrencias": 5, "com_vitima": -5}.get(campo, 0)),
                    textcoords="offset points", va="center", size=11, color=cor, weight="bold")
        pico = df.loc[df[campo].idxmax()]
        if campo != "com_vitima":
            ax.annotate(numero(pico[campo]), (pico.ano, pico[campo]), xytext=(0, 9),
                        textcoords="offset points", ha="center", color=cor, weight="bold")
    superior.fill_between(df.ano, df.com_vitima, df.ocorrencias, color=CLARO, zorder=-1)
    superior.set(ylim=(0, 220000), yticks=range(0, 200001, 50000), xticks=[])
    inferior.set(ylim=(4500, 9650), yticks=[5000, 7000, 9000], xticks=range(2007, 2026, 2))
    superior.legend(loc="lower left", bbox_to_anchor=(-.01, 1.015), frameon=False,
                    borderaxespad=0, labelcolor="linecolor", fontsize=10)
    inferior.legend(loc="lower left", bbox_to_anchor=(-.01, 1.06), frameon=False,
                    borderaxespad=0, labelcolor="linecolor", fontsize=10)
    salvar(fig, "serie_historica_quebras")


def bat_por(campo):
    df = ler("uf_resumo_anual").query("ano >= 2017 and eh_ano_completo")
    g = df.groupby(campo)[["ocorrencias", "mortos"]].sum()
    g["taxa"] = 100 * g.mortos / g.ocorrencias
    return g


def regioes():
    g = bat_por("regiao").sort_values("ocorrencias", ascending=False)
    nacional = 100 * g.mortos.sum() / g.ocorrencias.sum()
    fig = moldura(2, "Distribuição regional", "Sudeste lidera em volume e Nordeste em letalidade",
                  "BAT  ·  2017–2025  ·  Regiões ordenadas pelo total de sinistros em nove anos fechados.",
                  "Fonte  PRF  ·  A letalidade divide o total de mortos pelo de sinistros e multiplica por 100. Não considera o fluxo viário.")
    volume = eixo(fig, [.19, .165, .355, .5], None)
    taxa = eixo(fig, [.61, .165, .32, .5], None)
    y = np.arange(len(g))
    for ax, titulo in ((volume, "Sinistros registrados"), (taxa, "Mortos por 100 sinistros")):
        ax.set(ylim=(4.5, -.5), xticks=[], yticks=[])
        ax.set_title(titulo, loc="left", color=TINTA, weight="bold", size=12, pad=30)
        for linha in y[:-1]:
            ax.axhline(linha+.5, color=LINHA, lw=.7)
    volume.set_yticks(y, g.index, color=TINTA, weight="bold", fontsize=11)
    volume.set_xlim(0, g.ocorrencias.max() * 1.29)
    barras = volume.barh(y, g.ocorrencias, height=.45, color=[AZUL] + ["#5DABA8"] * 4)
    volume.bar_label(barras, labels=[numero(n) for n in g.ocorrencias], padding=6, color=TINTA, weight="bold")
    taxa.set_xlim(0, 14.6)
    taxa.axvline(nacional, color=CINZA, ls=(0, (3, 3)), lw=1)
    taxa.text(nacional, 1.016, f"Brasil  {numero(nacional, 2)}", transform=taxa.get_xaxis_transform(),
              size=9.5, color=CINZA, ha="center")
    for i, valor in enumerate(g.taxa):
        cor = COBRE if valor == g.taxa.max() else AZUL
        taxa.hlines(i, 0, valor, color=cor, lw=2.3)
        taxa.scatter(valor, i, color=cor, s=75, zorder=3)
        taxa.text(14.55, i, numero(valor, 2), va="center", ha="right", color=cor, weight="bold", size=11)
    salvar(fig, "comparativo_regioes_ufs")


def trechos():
    df = ler("hotspots_10km").query("atende_corte_minimo")
    x, y = df.ocorrencias.median(), df.severidade.median()
    ambos = (df.ocorrencias > x) & (df.severidade > y)
    fig = moldura(3, "Trechos de 10 km", "Onde frequência e severidade superam as medianas?",
                  f"BAT  ·  2017–2025  ·  {numero(len(df))} trechos com pelo menos 20 sinistros. Cada ponto representa um trecho.",
                  "Fonte  PRF  ·  Severidade = (mortos + feridos graves) × 100 / sinistros. Uma ocorrência pode ter várias vítimas.")
    ax = eixo(fig, [.105, .22, .59, .5])
    ax.set_xscale("log")
    ax.set_xlim(18, 6300)
    ax.set_ylim(0, 200)
    ax.fill_between([x, 6300], y, 200, color=CLARO, zorder=-2)
    ax.axvline(x, ls="--", color=AZUL, lw=1)
    ax.axhline(y, ls="--", color=AZUL, lw=1)
    for filtro, cor, opacidade in [(~ambos, "#447E88", .27), (ambos, COBRE, .58)]:
        ax.scatter(df.ocorrencias[filtro], df.severidade[filtro], c=cor, s=12, alpha=opacidade, lw=0)
    ticks = [20, 40, 100, 200, 500, 1000, 2000, 5000]
    ax.set_xticks(ticks, [numero(t) for t in ticks])
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_yticks(range(0, 201, 50))
    ax.set_xlabel("Sinistros por trecho  ·  escala logarítmica", color=TINTA, labelpad=10)
    ax.set_ylabel("Mortos e feridos graves por 100 sinistros", color=TINTA, labelpad=10)
    ax.text(x, 1.028, f"Mediana  {numero(x)}", transform=ax.get_xaxis_transform(),
            ha="center", color=AZUL, size=9.5, weight="bold")
    ax.text(5700, y+5, f"Mediana  {numero(y, 2)}", ha="right", color=AZUL, size=9.5,
            weight="bold", bbox=dict(fc=CLARO, ec="none", pad=1.5))
    fig.text(.738, .661, numero(ambos.sum()), color=COBRE, size=26, weight="bold")
    fig.text(.738, .557, "trechos acima das duas\nmedianas, destacados\nem laranja.", color=TINTA,
             size=11, linespacing=1.4)
    fig.text(.738, .433, "Sensibilidade ao corte", color=AZUL, size=11, weight="bold")
    fig.text(.738, .225, "Com poucos sinistros,\na taxa varia mais. Um caso\ncom várias vítimas pode\nmudar a posição do trecho.\nTeste também o corte de\n100 sinistros.", color=CINZA, size=10.5, linespacing=1.45)
    salvar(fig, "frequencia_vs_severidade_trechos")


def pistas():
    pistas = bat_por("tipo_pista").sort_values("taxa", ascending=False)
    meta = json.loads((DADOS / "stats_meta.json").read_bytes())
    termos = {
        "tipo_pista[Simples]": "Simples × dupla",
        "regiao[Nordeste]": "Nordeste × Sudeste",
        "fase_dia[Plena Noite]": "Noite × pleno dia",
        "eh_fim_semana": "Sáb–dom × seg–sex",
        "uso_solo[Rural]": "Rural × urbano",
        "tipo_pista[Múltipla]": "Múltipla × dupla",
    }
    modelo = pd.read_csv(DADOS / "stats_logit_or.csv").set_index("termo").loc[list(termos)]
    fig = moldura(4, "Infraestrutura e gravidade", "Pistas simples têm maior letalidade observada",
                  f"BAT  ·  2017–2025  ·  Logit com controle por região  ·  N = {numero(meta['n_efetivo'])}"
                  f"  ·  Pseudo-R² de McFadden = {numero(meta['pseudo_r2_mcfadden'], 5)}",
                  "Fonte  PRF  ·  OR acima de 1 indica maior chance ajustada de desfecho grave ou fatal. A associação não estabelece causa.")
    ax = eixo(fig, [.062, .223, .262, .365], None)
    ax.set(ylim=(0, 13.5), yticks=[])
    barras = ax.bar(pistas.index, pistas.taxa, color=[AZUL, VERDE, "#6BAFAC"], width=.61)
    ax.bar_label(barras, labels=[numero(v, 2) for v in pistas.taxa], color=TINTA, weight="bold", size=12, padding=6)
    ax.axhline(0, color=LINHA, lw=1.5)
    fig.text(.055, .685, "Mortos por 100 sinistros", color=TINTA, weight="bold", size=12)
    fig.text(.055, .635, "Taxas brutas por tipo de pista", color=CINZA, size=10)
    fig.add_artist(Line2D([.35, .35], [.165, .73], transform=fig.transFigure, color=LINHA, lw=1))
    fig.text(.385, .685, "Chance de morte ou ferimento grave", color=TINTA, weight="bold", size=12)
    fig.text(.385, .635, "Contrastes selecionados do modelo", color=CINZA, size=10)
    fig.text(.94, .635, "OR   [IC 95%]", color=CINZA, ha="right", size=10)
    ax = eixo(fig, [.598, .207, .173, .39], None)
    ax.set(xlim=(.86, 1.69), ylim=(len(modelo)-.5, -.5), yticks=[])
    ax.axvline(1, ls="--", lw=1.3, color=CINZA)
    ticks = [1, 1.3, 1.6]
    ax.set_xticks(ticks, [numero(v, 1) for v in ticks])
    for i, r in enumerate(modelo.itertuples()):
        cor = COBRE if i == 0 else AZUL
        ax.hlines(i, .86, 1.69, color=LINHA, lw=.65, zorder=0)
        ax.errorbar(r.odds_ratio, i, xerr=[[r.odds_ratio - r.ic95_inf], [r.ic95_sup - r.odds_ratio]],
                    color=cor, fmt="o", ms=5.5, capsize=4, lw=1.7)
        ax.text(-.035, i, termos[r.Index], transform=ax.get_yaxis_transform(), ha="right", va="center",
                color=TINTA, size=9.7)
        ic = f"{numero(r.odds_ratio, 3)}   [{numero(r.ic95_inf, 3)}–{numero(r.ic95_sup, 3)}]"
        ax.text(1.98, i, ic, transform=ax.get_yaxis_transform(), ha="right", va="center", color=cor,
                weight="bold" if i == 0 else "normal", size=10)
    salvar(fig, "pista_e_odds_ratios")


def main():
    SAIDA.mkdir(exist_ok=True, parents=True)
    with plt.rc_context({"font.family": "DejaVu Sans", "font.size": 10}):
        historico()
        regioes()
        trechos()
        pistas()


if __name__ == "__main__":
    main()
