import json

import httpx
import pytest

from idalgo_qualifier import crm
from idalgo_qualifier.icp import pontuar
from idalgo_qualifier.modelo import Cnae, Empresa

TOKEN = "token-de-teste-secreto"


def empresa(**kw):
    base = dict(cnpj="00000000000191", razao_social="EMPRESA TESTE", cnae_principal=Cnae("6499999"),
                porte="DEMAIS", capital_social=5_000_000, municipio="SAO PAULO", uf="SP", situacao="ATIVA")
    base.update(kw)
    return Empresa(**base)


class CRMFalso:
    """Simula as rotas do HubSpot usadas por enviar()."""

    def __init__(self, existentes=None, status=None):
        self.existentes = existentes or {}
        self.status = status
        self.chamadas = []

    def __call__(self, req: httpx.Request):
        self.chamadas.append((req.method, req.url.path))
        assert req.headers["Authorization"] == f"Bearer {TOKEN}"
        if self.status:
            return httpx.Response(self.status)
        corpo = json.loads(req.content) if req.content else {}
        if req.url.path.endswith("/companies/search"):
            cnpj = corpo["filterGroups"][0]["filters"][0]["value"]
            res = [{"id": self.existentes[cnpj]}] if cnpj in self.existentes else []
            return httpx.Response(200, json={"results": res})
        if req.method == "POST" and req.url.path == "/crm/v3/objects/companies":
            return httpx.Response(201, json={"id": "999"})
        if req.method == "PATCH":
            return httpx.Response(200, json={"id": req.url.path.rsplit("/", 1)[1]})
        if req.url.path == "/account-info/v3/details":
            return httpx.Response(200, json={"portalId": 123})
        return httpx.Response(404)


def cliente(falso):
    return crm.cliente(token=TOKEN, transport=httpx.MockTransport(falso))


# Cenário: empresa qualificada nova
def test_qualificada_nova_e_criada_com_link():
    falso = CRMFalso()
    e = empresa()
    r = crm.enviar(e, pontuar(e), cliente(falso))
    assert r["acao"] == "criada" and r["id"] == "999"
    assert r["link"] == "https://app.hubspot.com/contacts/123/record/0-2/999"
    assert ("POST", "/crm/v3/objects/companies") in falso.chamadas


# Cenário: empresa que já está no CRM
def test_existente_e_atualizada_sem_duplicar():
    falso = CRMFalso(existentes={"00000000000191": "555"})
    e = empresa()
    r = crm.enviar(e, pontuar(e), cliente(falso))
    assert r["acao"] == "atualizada" and r["id"] == "555"
    assert ("POST", "/crm/v3/objects/companies") not in falso.chamadas


# Cenário: empresa não qualificada
def test_nao_qualificada_nao_envia():
    falso = CRMFalso()
    e = empresa(situacao="BAIXADA")
    with pytest.raises(crm.ErroCRM) as err:
        crm.enviar(e, pontuar(e), cliente(falso))
    assert err.value.tipo == "nao_qualificada"
    assert falso.chamadas == []


# Cenário: CRM sem acesso
@pytest.mark.parametrize("status", [401, 403])
def test_sem_acesso_nao_expoe_o_token(status):
    e = empresa()
    with pytest.raises(crm.ErroCRM) as err:
        crm.enviar(e, pontuar(e), cliente(CRMFalso(status=status)))
    assert err.value.tipo == "sem_acesso"
    assert TOKEN not in str(err.value)


def test_token_ausente(monkeypatch):
    monkeypatch.delenv("HUBSPOT_TOKEN", raising=False)
    monkeypatch.setattr(crm, "ENV", crm.ENV.with_name("nao-existe.env"))
    with pytest.raises(crm.ErroCRM) as err:
        crm.cliente()
    assert err.value.tipo == "sem_acesso"
