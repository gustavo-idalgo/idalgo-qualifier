"""Servidor MCP do idalgo-qualifier."""

import json
import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import crm, icp, receita
from .modelo import Cnae, Empresa

mcp = MCPServer(
    "idalgo-qualifier",
    instructions=(
        "Qualifica contas B2B por ICP. Use buscar_empresa para obter os dados públicos "
        "pelo CNPJ, pontuar_icp para a nota e enviar_para_crm só para as qualificadas."
    ),
)


LOG = Path(os.environ.get("IDALGO_LOG", Path(__file__).resolve().parents[2] / "evals" / "chamadas.jsonl"))


def _registrar(ferramenta: str, cnpj: str, resultado: str) -> None:
    """Guarda cada chamada (hora, ferramenta, CNPJ, resultado) para o juiz conferir a ordem (A3)."""
    try:
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"hora": datetime.now().isoformat(timespec="seconds"), "ferramenta": ferramenta,
                                "cnpj": cnpj, "resultado": resultado}, ensure_ascii=False) + "\n")
    except OSError:
        pass


@mcp.tool()
def ping() -> str:
    """Confere se o servidor está no ar. Devolve "pong"."""
    return "pong"


@mcp.tool()
def buscar_empresa(cnpj: str) -> dict:
    """Busca os dados públicos de uma empresa brasileira pelo CNPJ (fonte: Receita, via BrasilAPI).

    Use para obter os dados que pontuar_icp precisa. Aceita o CNPJ com ou sem pontuação.
    Devolve razão social, CNAE principal e secundários, porte, capital social, município, UF,
    data de abertura e situação cadastral. Campos que a fonte não traz vêm vazios: não os invente.
    Erros: CNPJ inválido (nada é consultado), não encontrado, ou fonte indisponível (tente de novo).
    """
    try:
        dados = asdict(receita.buscar_empresa(cnpj))
    except receita.ErroBusca as e:
        _registrar("buscar_empresa", receita.limpar_cnpj(cnpj), f"erro:{e.tipo}")
        raise ToolError(f"[{e.tipo}] {e}") from e
    _registrar("buscar_empresa", dados["cnpj"], "ok")
    return dados


def _empresa_de_dict(d: dict) -> Empresa:
    def cnae(x):
        return Cnae(str(x["codigo"]).zfill(7), x.get("descricao")) if x else None

    return Empresa(
        cnpj=receita.limpar_cnpj(d.get("cnpj", "")),
        razao_social=d.get("razao_social"),
        cnae_principal=cnae(d.get("cnae_principal")),
        cnaes_secundarios=tuple(cnae(x) for x in d.get("cnaes_secundarios") or []),
        porte=d.get("porte"),
        capital_social=d.get("capital_social"),
        municipio=d.get("municipio"),
        uf=d.get("uf"),
        data_abertura=d.get("data_abertura"),
        situacao=d.get("situacao"),
    )


@mcp.tool()
def pontuar_icp(empresa: dict) -> dict:
    """Dá uma nota de 0 a 100 de aderência ao ICP para uma empresa, com o motivo de cada critério.

    Passe exatamente o objeto devolvido por buscar_empresa (não monte nem complete os campos).
    A nota é calculada por regras fixas (atividade, tamanho e região; empresa inativa não qualifica).
    Devolve nota, qualificada (true ou false), o corte usado e os critérios com pontos e motivo.
    Ao responder ao usuário, explique a nota usando esses motivos.
    """
    r = icp.pontuar(_empresa_de_dict(empresa))
    _registrar("pontuar_icp", r.cnpj, f"nota {r.nota}, {'qualificada' if r.qualificada else 'nao qualificada'}")
    return asdict(r)


@mcp.tool()
def enviar_para_crm(empresa: dict) -> dict:
    """Envia uma empresa qualificada para o CRM (HubSpot), com a nota e os motivos do ICP.

    Passe o objeto devolvido por buscar_empresa. A ferramenta recalcula a nota com pontuar_icp e
    só envia se a empresa estiver qualificada; caso contrário, devolve um erro explicando o motivo.
    Se o CNPJ já existe no CRM, atualiza o registro em vez de criar outro.
    Devolve a ação (criada ou atualizada), o id e o link do registro.
    """
    e = _empresa_de_dict(empresa)
    try:
        with crm.cliente() as c:
            r = crm.enviar(e, icp.pontuar(e), c)
    except crm.ErroCRM as err:
        _registrar("enviar_para_crm", e.cnpj, f"erro:{err.tipo}")
        raise ToolError(f"[{err.tipo}] {err}") from err
    _registrar("enviar_para_crm", e.cnpj, r["acao"])
    return r


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
