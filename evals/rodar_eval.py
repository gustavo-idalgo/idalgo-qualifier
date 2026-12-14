"""T9. Eval da pontuação: compara o esperado com o obtido e testa cortes e tetos de capital (A1, A2, R6).

Uso: uv run python evals/rodar_eval.py [--atualizar]
Os dados de cada empresa ficam em evals/dados.json (só os campos do modelo, sem dados pessoais).
--atualizar busca tudo de novo na fonte.
"""

import copy
import json
import sys
import time
import tomllib
from dataclasses import asdict
from datetime import date
from pathlib import Path

from idalgo_qualifier.icp import carregar_config, pontuar
from idalgo_qualifier.modelo import Cnae, Empresa
from idalgo_qualifier.receita import buscar_empresa

AQUI = Path(__file__).parent
CORTES = [60, 70, 80]
TETOS = [50_000_000, 200_000_000, 1_000_000_000]


def carregar_dados(casos, atualizar: bool) -> dict[str, Empresa]:
    arq = AQUI / "dados.json"
    bruto = {} if atualizar or not arq.exists() else json.loads(arq.read_text(encoding="utf-8"))
    for c in casos:
        if c["cnpj"] not in bruto:
            bruto[c["cnpj"]] = asdict(buscar_empresa(c["cnpj"]))
            time.sleep(0.5)
    arq.write_text(json.dumps(bruto, ensure_ascii=False, indent=1), encoding="utf-8")

    def emp(d):
        cn = lambda x: Cnae(x["codigo"], x.get("descricao")) if x else None
        return Empresa(**{**d, "cnae_principal": cn(d["cnae_principal"]),
                          "cnaes_secundarios": tuple(cn(x) for x in d["cnaes_secundarios"])})

    return {k: emp(v) for k, v in bruto.items()}


def medir(casos, empresas, cfg):
    linhas, acertos, vp, fp, fn = [], 0, 0, 0, 0
    for c in casos:
        r = pontuar(empresas[c["cnpj"]], cfg)
        ok = r.qualificada == c["esperado"]
        acertos += ok
        vp += r.qualificada and c["esperado"]
        fp += r.qualificada and not c["esperado"]
        fn += (not r.qualificada) and c["esperado"]
        linhas.append((c, r, ok))
    return acertos, vp, fp, fn, linhas


def main():
    casos = tomllib.loads((AQUI / "casos.toml").read_text(encoding="utf-8"))["caso"]
    empresas = carregar_dados(casos, "--atualizar" in sys.argv)
    base = carregar_config()
    n = len(casos)
    out = [f"# Eval da pontuação ({date.today().isoformat()})", "",
           f"{n} casos. Esperado = julgamento do Idalgo. Acerto = qualificada igual ao esperado.", "",
           "## Grade de cortes e tetos de capital", "",
           "| Corte | Teto de capital | Acertos | Falsos positivos | Falsos negativos |", "|---|---|---|---|---|"]
    for corte in CORTES:
        for teto in TETOS:
            cfg = copy.deepcopy(base)
            cfg["corte"], cfg["tamanho"]["capital_maximo"] = corte, teto
            a, vp, fp, fn, _ = medir(casos, empresas, cfg)
            atual = " (atual)" if corte == base["corte"] and teto == base["tamanho"]["capital_maximo"] else ""
            out.append(f"| {corte} | R$ {teto/1e6:,.0f} mi{atual} | {a}/{n} | {fp} | {fn} |")
    a, vp, fp, fn, linhas = medir(casos, empresas, base)
    out += ["", f"## Detalhe na configuração atual (corte {base['corte']}, teto R$ {base['tamanho']['capital_maximo']/1e6:,.0f} mi)", "",
            "| Empresa | Esperado | Obtido | Nota | Resultado | Motivos |", "|---|---|---|---|---|---|"]
    for c, r, ok in linhas:
        motivos = "; ".join(x.motivo for x in r.criterios)
        out.append(f"| {c['nome']} | {'qualifica' if c['esperado'] else 'não'} | {'qualifica' if r.qualificada else 'não'} "
                   f"| {r.nota} | {'✓ acerto' if ok else '✗ erro'} | {motivos} |")
    pasta = AQUI / "resultados"
    pasta.mkdir(exist_ok=True)
    arq = pasta / f"pontuacao-{date.today().isoformat()}.md"
    if arq.exists():
        n_ = 2
        while (pasta / f"pontuacao-{date.today().isoformat()}-{n_}.md").exists():
            n_ += 1
        arq = pasta / f"pontuacao-{date.today().isoformat()}-{n_}.md"
    arq.write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out[:4 + 3 + len(CORTES) * len(TETOS)]))
    print(f"\nRelatório: {arq}")


if __name__ == "__main__":
    main()
