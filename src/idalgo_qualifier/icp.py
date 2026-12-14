"""F2. Pontua uma empresa contra o ICP com regras (R3): nota de 0 a 100 e motivo por critério."""

import tomllib
from pathlib import Path

from .modelo import Empresa, Resultado, ResultadoCriterio

CONFIG = Path(__file__).resolve().parents[2] / "config" / "icp.toml"


def carregar_config(caminho: Path = CONFIG) -> dict:
    return tomllib.loads(caminho.read_text(encoding="utf-8"))


def _brl(valor: float) -> str:
    return f"R$ {valor:,.0f}".replace(",", ".")


def _financeira(cnae, c: dict) -> bool:
    return cnae.divisao in c["divisoes_financeiras"] and not any(
        cnae.codigo.startswith(g) for g in c.get("grupos_excluidos", [])
    )


def _atividade(e: Empresa, c: dict) -> ResultadoCriterio:
    if e.cnae_principal is None:
        return ResultadoCriterio("atividade", 0, "0: atividade principal não disponível na fonte")
    p = e.cnae_principal
    if _financeira(p, c):
        return ResultadoCriterio("atividade", c["pontos"], f"+{c['pontos']}: atividade principal {p.formatado}, serviços financeiros")
    if p.divisao in c["divisoes_software"]:
        fin = [s for s in e.cnaes_secundarios if _financeira(s, c)]
        if fin:
            n = c["pontos_software_com_financeiro"]
            return ResultadoCriterio("atividade", n, f"+{n}: atividade principal {p.formatado} (software ou dados) com atividade financeira secundária {fin[0].formatado}")
    return ResultadoCriterio("atividade", 0, f"0: atividade principal {p.formatado} fora do ICP")


def _tamanho(e: Empresa, c: dict) -> ResultadoCriterio:
    if e.porte is None:
        return ResultadoCriterio("tamanho", 0, "0: porte não disponível na fonte")
    if e.porte != c["porte"]:
        return ResultadoCriterio("tamanho", 0, f"0: porte {e.porte}, abaixo do ICP")
    if e.capital_social is None:
        return ResultadoCriterio("tamanho", 0, f"0: porte {e.porte}; capital social não disponível na fonte")
    faixa = f"{_brl(c['capital_minimo'])} a {_brl(c['capital_maximo'])}"
    if c["capital_minimo"] <= e.capital_social <= c["capital_maximo"]:
        return ResultadoCriterio("tamanho", c["pontos"], f"+{c['pontos']}: porte {e.porte} e capital {_brl(e.capital_social)} na faixa de {faixa}")
    n = c["pontos_abaixo_do_piso"]
    return ResultadoCriterio("tamanho", n, f"{'+' if n else ''}{n}: capital {_brl(e.capital_social)} abaixo da faixa de {faixa}")


def _grande_demais(e: Empresa, c: dict) -> bool:
    return e.capital_social is not None and e.capital_social > c["capital_maximo"]


def _regiao(e: Empresa, c: dict) -> ResultadoCriterio:
    if e.uf is None:
        return ResultadoCriterio("regiao", 0, "0: UF não disponível na fonte")
    if e.uf in c["ufs"]:
        return ResultadoCriterio("regiao", c["pontos"], f"+{c['pontos']}: {e.uf}, no Sudeste")
    return ResultadoCriterio("regiao", 0, f"0: {e.uf}, fora do Sudeste")


def pontuar(e: Empresa, config: dict | None = None) -> Resultado:
    cfg = config or carregar_config()
    corte = cfg["corte"]
    exigida = cfg["situacao"]["exigida"]
    if e.situacao != exigida:
        situacao = e.situacao or "não disponível na fonte"
        motivo = ResultadoCriterio("situacao", 0, f"empresa não está ativa (situação: {situacao}); não qualifica, independentemente dos outros critérios")
        return Resultado(e.cnpj, 0, False, corte, (motivo,))
    tam = cfg["tamanho"]
    if _grande_demais(e, tam):
        motivo = ResultadoCriterio(
            "tamanho", 0,
            f"capital {_brl(e.capital_social)} acima de {_brl(tam['capital_maximo'])}: grande demais para o ICP; não qualifica, independentemente dos outros critérios",
        )
        return Resultado(e.cnpj, 0, False, corte, (motivo,))
    criterios = (_atividade(e, cfg["atividade"]), _tamanho(e, cfg["tamanho"]), _regiao(e, cfg["regiao"]))
    nota = sum(r.pontos for r in criterios)
    return Resultado(e.cnpj, nota, nota >= corte, corte, criterios)
