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


def _empresa_fake(cnpj):
    from idalgo_qualifier.modelo import Cnae, Empresa

    grande = cnpj == "60701190000104"
    return Empresa(cnpj=cnpj, razao_social=f"EMPRESA {cnpj}", cnae_principal=Cnae("6499999"), porte="DEMAIS",
                   capital_social=76_200_000_000 if grande else 5_000_000, uf="SP", situacao="ATIVA")


@pytest.mark.anyio
async def test_qualificar_empresas_lista_sem_envio(monkeypatch):
    import json

    import idalgo_qualifier.server as s

    monkeypatch.setattr(s.receita, "buscar_empresa", lambda c: _empresa_fake(s.receita.limpar_cnpj(c)))
    monkeypatch.setattr(s.crm, "cliente", lambda: (_ for _ in ()).throw(AssertionError("não deveria enviar")))
    async with Client(mcp) as client:
        r = await client.call_tool("qualificar_empresas", {"cnpjs": ["27.084.098/0001-69", "60.701.190/0001-04"]})
    linhas = [json.loads(c.text) for c in r.content]
    assert [l["qualificada"] for l in linhas] == [True, False]
    assert all("crm" not in l for l in linhas)


@pytest.mark.anyio
async def test_qualificar_empresas_envia_so_qualificadas_e_isola_erro(monkeypatch):
    import json

    import idalgo_qualifier.server as s

    def busca(c):
        n = s.receita.limpar_cnpj(c)
        if n == "123":
            raise s.receita.ErroBusca("cnpj_invalido", "CNPJ inválido")
        return _empresa_fake(n)

    enviados = []

    class C:
        def close(self):
            pass

    monkeypatch.setattr(s.receita, "buscar_empresa", busca)
    monkeypatch.setattr(s.crm, "cliente", lambda: C())
    monkeypatch.setattr(s.crm, "enviar", lambda e, r, c: enviados.append(e.cnpj) or {"acao": "criada", "id": "1", "link": "L"})
    async with Client(mcp) as client:
        r = await client.call_tool("qualificar_empresas", {"cnpjs": ["123", "27084098000169", "60701190000104"], "enviar": True})
    linhas = [json.loads(c.text) for c in r.content]
    assert linhas[0]["erro"]["tipo"] == "cnpj_invalido"
    assert linhas[1]["crm"]["acao"] == "criada" and "crm" not in linhas[2]
    assert enviados == ["27084098000169"]
