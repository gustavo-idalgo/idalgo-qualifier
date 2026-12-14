"""Servidor MCP do idalgo-qualifier."""

from dataclasses import asdict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import icp, receita
from .modelo import Cnae, Empresa

mcp = MCPServer(
    "idalgo-qualifier",
    instructions=(
        "Qualifica contas B2B por ICP. Use buscar_empresa para obter os dados públicos "
        "pelo CNPJ, pontuar_icp para a nota e enviar_para_crm só para as qualificadas."
    ),
)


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
        return asdict(receita.buscar_empresa(cnpj))
    except receita.ErroBusca as e:
        raise ToolError(f"[{e.tipo}] {e}") from e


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
    return asdict(icp.pontuar(_empresa_de_dict(empresa)))


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
