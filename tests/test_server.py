import sys

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from idalgo_qualifier.server import mcp


@pytest.mark.anyio
async def test_ping_em_processo():
    async with Client(mcp) as client:
        result = await client.call_tool("ping", {})
    assert result.content[0].text == "pong"


@pytest.mark.anyio
async def test_ping_por_stdio():
    params = StdioServerParameters(command=sys.executable, args=["-m", "idalgo_qualifier.server"])
    async with Client(params) as client:
        tools = await client.list_tools()
        result = await client.call_tool("ping", {})
    assert "ping" in [t.name for t in tools.tools]
    assert result.content[0].text == "pong"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_buscar_empresa_cnpj_invalido_vira_erro_da_ferramenta():
    async with Client(mcp) as client:
        result = await client.call_tool("buscar_empresa", {"cnpj": "123"})
    assert result.is_error
    assert "cnpj_invalido" in result.content[0].text
