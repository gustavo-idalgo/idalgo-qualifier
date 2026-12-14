"""Servidor MCP do idalgo-qualifier."""

from mcp.server import MCPServer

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


def main() -> None:
    mcp.run()  # stdio


if __name__ == "__main__":
    main()
