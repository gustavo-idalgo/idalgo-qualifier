import sys

import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from idalgo_qualifier.server import mcp


@pytest.fixture(autouse=True)
def log_temporario(tmp_path, monkeypatch):
    import idalgo_qualifier.server as s
    monkeypatch.setattr(s, "LOG", tmp_path / "chamadas.jsonl")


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


@pytest.mark.anyio
async def test_pontuar_icp_aceita_a_saida_de_buscar_empresa():
    from dataclasses import asdict

    from idalgo_qualifier.modelo import Cnae, Empresa

    e = Empresa(cnpj="00000000000191", cnae_principal=Cnae("6499999", "x"), porte="DEMAIS",
                capital_social=5_000_000.0, uf="RJ", situacao="ATIVA")
    async with Client(mcp) as client:
        result = await client.call_tool("pontuar_icp", {"empresa": asdict(e)})
    assert not result.is_error
    import json

    dados = json.loads(result.content[0].text)
    assert dados["nota"] == 100
    assert dados["qualificada"] is True
