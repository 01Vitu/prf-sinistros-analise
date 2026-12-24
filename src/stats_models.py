"""Associações com a gravidade entre ocorrências registradas, sem inferência causal."""

import json
import warnings

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import linprog
from scipy.stats import chi2_contingency


ALVO = "eh_grave_ou_fatal"
REFERENCIAS = {
    "regiao": "Sudeste",
    "tipo_pista": "Dupla",
    "uso_solo": "Urbano",
    "fase_dia": "Pleno dia",
    "condicao_meteorologica": "Céu Claro",
}
FATORES = (*REFERENCIAS, "tipo_acidente")
# Seleção temática anterior ao ajuste. Reta fica fora e cruzamento é constante no BAT.
BINARIAS = ("eh_fim_semana", "tracado_curva", "tracado_aclive", "tracado_declive",
            "tracado_em_obras", "tracado_intersecao_de_vias")
LIMIAR_RARAS = 0.005


def testes_independencia(dados):
    linhas = []
    for fator in FATORES:
        tabela = pd.crosstab(dados[fator], dados[ALVO], dropna=True)
        chi2, p, gl, esperados = chi2_contingency(tabela, correction=False)
        n = int(tabela.to_numpy().sum())
        linhas.append({
            "variavel": fator, "n": n, "descartados_nulos": len(dados) - n,
            "categorias": len(tabela), "chi2": float(chi2), "gl": int(gl), "p_valor": float(p),
            "v_cramer": float(np.sqrt(chi2 / (n * min(tabela.shape[0]-1, tabela.shape[1]-1)))),
            "esperado_minimo": float(esperados.min()), "celulas_esperadas_lt5": int((esperados < 5).sum()),
        })
    return sorted(linhas, key=lambda item: -item["v_cramer"])


def matriz_logit(dados):
    # Codificação de tratamento equivalente a C(fator, Treatment(reference=...)).
    # tipo_acidente participa do qui-quadrado, mas não é preditor nem critério de descarte.
    base = dados[[ALVO, *REFERENCIAS, *BINARIAS]].dropna()
    termos = {"const": ("intercepto", "base", "perfil de referência")}
    blocos = []
    raras = {}
    for fator, referencia in REFERENCIAS.items():
        valores = base[fator]
        fracoes = valores.value_counts(normalize=True)
        if referencia not in fracoes.index:
            raise ValueError(f"Referência ausente em {fator}: {referencia}")
        raras[fator] = sorted(k for k, pct in fracoes.items()
                              if pct < LIMIAR_RARAS and k != referencia)
        agrupado = valores.where(~valores.isin(raras[fator]), "Outros")
        indicadores = pd.get_dummies(agrupado, dtype=float).drop(columns=referencia)
        nomes = []
        for categoria in indicadores.columns:
            nome = f"{fator}[{categoria}]"
            termos[nome] = (fator, categoria, referencia)
            nomes.append(nome)
        indicadores.columns = nomes
        blocos.append(indicadores)
    for nome in BINARIAS:
        termos[nome] = (nome, "Sim", "Não")
    blocos.append(base[list(BINARIAS)].astype(float))
    x = sm.add_constant(pd.concat(blocos, axis=1), has_constant="add")
    return base[ALVO].astype(float), x, termos, raras


def diagnosticar(x, y):
    # Valores singulares por X'X e VIF sem intercepto, antes do ajuste.
    matriz = x.to_numpy()
    gram = matriz.T @ matriz
    autovalores = np.linalg.eigvalsh(gram)
    if autovalores[0] <= np.finfo(float).eps * len(gram) * autovalores[-1]:
        raise ValueError("Matriz do Logit sem posto completo. Reveja as categorias e flags.")
    cov = gram[1:, 1:] - np.outer(gram[1:, 0], gram[0, 1:]) / gram[0, 0]
    desvios = np.sqrt(cov.diagonal())
    vif = np.linalg.inv(cov / np.outer(desvios, desvios)).diagonal()

    # Separação completa ou quase completa existe se todas as margens assinadas
    # podem ser não negativas e pelo menos uma é positiva. Por reescala a soma
    # pode ser >= 1. Perfis idênticos não alteram a viabilidade do sistema.
    perfis = x.assign(resposta=y).drop_duplicates()
    sinal = 2 * perfis.pop("resposta").to_numpy() - 1
    margens = perfis.to_numpy() * sinal[:, None]
    teste = linprog(np.zeros(x.shape[1]), A_ub=-np.vstack((margens, margens.sum(axis=0))),
                    b_ub=np.r_[np.zeros(len(margens)), -1.0], bounds=(None, None), method="highs")
    if teste.success:
        raise ValueError("Separação completa ou quase completa detectada no Logit.")
    if teste.status != 2:
        raise RuntimeError(f"Verificação de separação inconclusiva: {teste.message}")
    return {
        "posto": x.shape[1], "numero_condicao": float(np.sqrt(autovalores[-1] / autovalores[0])),
        "vif_maximo": float(vif.max()), "vif_por_termo": dict(zip(x.columns[1:], vif.tolist())),
        "separacao_detectada": False, "metodo_separacao": "Viabilidade linear das margens assinadas",
    }


def ajustar(dados):
    y, x, termos, raras = matriz_logit(dados)
    diagnosticos = diagnosticar(x, y)
    avisos = [
        "Associações condicionais entre sinistros registrados. Não representam efeitos causais.",
        "Sem volume médio diário (VMD) ou fluxo, não se estima risco por veículo ou por km percorrido.",
        "IC de Wald com erros padrão convencionais. Dependência espacial ou temporal pode afetar a precisão.",
        "Valores p iguais a zero indicam limite de precisão numérica. Os seis testes são exploratórios.",
    ]
    if diagnosticos["vif_maximo"] >= 5:
        avisos.append("VIF de pelo menos 5. Investigue a colinearidade antes de interpretar coeficientes.")
    with warnings.catch_warnings(record=True) as alertas:
        warnings.simplefilter("always")
        ajuste = sm.Logit(y, x, check_rank=False).fit(disp=False, maxiter=100)
    avisos.extend(str(a.message) for a in alertas)
    if not ajuste.mle_retvals["converged"] or not np.isfinite(ajuste.bse).all():
        raise RuntimeError("Logit sem convergência ou com erros padrão inválidos.")
    ic = np.exp(ajuste.conf_int().to_numpy())
    estimativas = pd.DataFrame({
        "termo": x.columns, "variavel": [termos[k][0] for k in x.columns],
        "categoria": [termos[k][1] for k in x.columns], "referencia": [termos[k][2] for k in x.columns],
        "coeficiente": ajuste.params.to_numpy(), "odds_ratio": np.exp(ajuste.params.to_numpy()),
        "ic95_inf": ic[:, 0], "ic95_sup": ic[:, 1], "p_valor": ajuste.pvalues.to_numpy(),
        "n_efetivo": len(y),
    })
    meta = {
        "modelo": "statsmodels.Logit", "desfecho": ALVO, "referencias": REFERENCIAS,
        "preditores_binarios": list(BINARIAS), "limiar_raras_fracao": LIMIAR_RARAS,
        "categorias_em_outros": raras, "n_base": len(dados), "n_efetivo": len(y),
        "descartados_nulos": len(dados) - len(y), "eventos": int(y.sum()),
        "convergiu": True, "iteracoes": int(ajuste.mle_retvals["iterations"]),
        "pseudo_r2_mcfadden": float(ajuste.prsquared), "diagnosticos": diagnosticos,
        "avisos": avisos, "qui_quadrado": "Pearson sem correção, categorias originais, exclusão por par de nulos e vazios.",
        "criterio_logit": "Casos completos do modelo. Categorias abaixo de 0,5% reunidas em Outros. "
                          "Cada flag binária contrasta presença com ausência, mantendo as demais constantes.",
    }
    return estimativas, meta


def executar(con, pasta):
    campos = [ALVO, *FATORES, *BINARIAS]
    dados = con.execute(f"""
        SELECT {', '.join(campos)} FROM bat_fechado WHERE uf IS NOT NULL
    """).fetchdf()
    for fator in FATORES:
        dados[fator] = dados[fator].replace("", pd.NA)
    chi = testes_independencia(dados)
    estimativas, meta = ajustar(dados)
    meta["anos"] = [r[0] for r in con.execute(
        "SELECT DISTINCT ano FROM bat_fechado WHERE uf IS NOT NULL ORDER BY ano").fetchall()]
    meta["recorte"] = "BAT desde 2017, anos completos, UF preenchida"
    meta["flags_tracado"] = con.execute("""
        SELECT countif(COLUMNS(lambda x: starts_with(x, 'tracado_') AND x != 'tracado_via'))
        FROM bat_fechado WHERE uf IS NOT NULL
    """).fetchdf().iloc[0].to_dict()
    pd.DataFrame(chi).to_parquet(pasta / "stats_chi2.parquet", index=False, compression="zstd")
    estimativas.to_csv(pasta / "stats_logit_or.csv", index=False, encoding="utf-8")
    (pasta / "stats_meta.json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    return chi, estimativas, meta
