"""Servidor MCP do idalgo-qualifier."""

from dataclasses import asdict

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from . import receita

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


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
