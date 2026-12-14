"""F3. Envia empresas qualificadas para o CRM (HubSpot), sem duplicar."""

import os
from pathlib import Path

import httpx

from . import http_util
from .modelo import Empresa, Resultado

BASE = "https://api.hubapi.com"
TIMEOUT = 20.0
ENV = Path(__file__).resolve().parents[2] / ".env"

PROPRIEDADES = [
    {"name": "cnpj", "label": "CNPJ", "type": "string", "fieldType": "text", "hasUniqueValue": True},
    {"name": "icp_nota", "label": "Nota ICP", "type": "number", "fieldType": "number"},
    {"name": "icp_motivos", "label": "Motivos da nota ICP", "type": "string", "fieldType": "textarea"},
]
GRUPO = "companyinformation"


class ErroCRM(Exception):
    """Erro de F3. `tipo` é "sem_acesso", "nao_qualificada" ou "crm_indisponivel". Nunca contém o token."""

    def __init__(self, tipo: str, mensagem: str):
        super().__init__(mensagem)
        self.tipo = tipo


def ler_token() -> str | None:
    token = os.environ.get("HUBSPOT_TOKEN")
    if not token and ENV.exists():
        for linha in ENV.read_text(encoding="utf-8").splitlines():
            if linha.startswith("HUBSPOT_TOKEN="):
                token = linha.split("=", 1)[1].strip()
    return token or None


def cliente(token: str | None = None, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    token = token if token is not None else ler_token()
    if not token:
        raise ErroCRM("sem_acesso", "Token do CRM ausente. Configure HUBSPOT_TOKEN no .env.")
    return httpx.Client(
        base_url=BASE, timeout=TIMEOUT, transport=transport, headers={"Authorization": f"Bearer {token}"}
    )


def _checar(r: httpx.Response) -> httpx.Response:
    if r.status_code == 429:
        raise ErroCRM("crm_indisponivel", "O CRM limitou o uso (HTTP 429) mesmo depois de novas tentativas. Tente mais tarde.")
    if r.status_code in (401, 403):
        raise ErroCRM("sem_acesso", f"O CRM recusou o acesso (HTTP {r.status_code}). Confira o token e os escopos.")
    if r.status_code >= 500:
        raise ErroCRM("crm_indisponivel", f"O CRM respondeu com erro {r.status_code}. Tente de novo.")
    return r


def _pedir(c: httpx.Client, metodo: str, url: str, **kw) -> httpx.Response:
    try:
        return _checar(http_util.pedir(c, metodo, url, **kw))
    except httpx.HTTPError as e:
        raise ErroCRM("crm_indisponivel", f"CRM indisponível ({type(e).__name__}).") from e


def criar_propriedades(c: httpx.Client) -> list[str]:
    """Cria as propriedades do projeto que ainda não existem. Pode rodar mais de uma vez."""
    criadas = []
    for p in PROPRIEDADES:
        if _pedir(c, "GET", f"/crm/v3/properties/companies/{p['name']}").status_code == 200:
            continue
        r = _pedir(c, "POST", "/crm/v3/properties/companies", json={**p, "groupName": GRUPO})
        if r.status_code not in (200, 201):
            raise ErroCRM("crm_indisponivel", f"Não consegui criar a propriedade {p['name']} (HTTP {r.status_code}).")
        criadas.append(p["name"])
    return criadas


def _motivos(res: Resultado) -> str:
    return "\n".join(c.motivo for c in res.criterios)


def enviar(empresa: Empresa, resultado: Resultado, c: httpx.Client) -> dict:
    """Cria ou atualiza a empresa no CRM. Não envia se não estiver qualificada."""
    if not resultado.qualificada:
        raise ErroCRM(
            "nao_qualificada",
            f"Empresa {empresa.cnpj} não qualificada (nota {resultado.nota}, corte {resultado.corte}); nada foi enviado.",
        )
    props = {
        "name": empresa.razao_social or empresa.cnpj,
        "cnpj": empresa.cnpj,
        "icp_nota": resultado.nota,
        "icp_motivos": _motivos(resultado),
    }
    if empresa.municipio:
        props["city"] = empresa.municipio
    if empresa.uf:
        props["state"] = empresa.uf
    busca = _pedir(
        c,
        "POST",
        "/crm/v3/objects/companies/search",
        json={"filterGroups": [{"filters": [{"propertyName": "cnpj", "operator": "EQ", "value": empresa.cnpj}]}], "limit": 1},
    ).json()
    if not busca.get("results"):
        manual = _pedir(
            c,
            "POST",
            "/crm/v3/objects/companies/search",
            json={"filterGroups": [{"filters": [
                {"propertyName": "name", "operator": "EQ", "value": props["name"]},
                {"propertyName": "cnpj", "operator": "NOT_HAS_PROPERTY"},
            ]}], "limit": 1},
        ).json()
        if manual.get("results"):
            id_ = manual["results"][0]["id"]
            return {"acao": "possivel_duplicado", "id": id_, "cnpj": empresa.cnpj, "nota": resultado.nota,
                    "link": link(c, id_),
                    "mensagem": "Já existe um registro sem CNPJ com o mesmo nome. Nada foi criado nem alterado: revise e junte à mão se for a mesma empresa."}
    if busca.get("results"):
        id_ = busca["results"][0]["id"]
        _pedir(c, "PATCH", f"/crm/v3/objects/companies/{id_}", json={"properties": props})
        acao = "atualizada"
    else:
        r = _pedir(c, "POST", "/crm/v3/objects/companies", json={"properties": props})
        if r.status_code not in (200, 201):
            raise ErroCRM("crm_indisponivel", f"O CRM não criou a empresa (HTTP {r.status_code}).")
        id_ = r.json()["id"]
        acao = "criada"
    return {"acao": acao, "id": id_, "cnpj": empresa.cnpj, "nota": resultado.nota, "link": link(c, id_)}


_portal: dict[int, int | None] = {}


def link(c: httpx.Client, id_: str) -> str | None:
    if id(c) not in _portal:
        r = _pedir(c, "GET", "/account-info/v3/details")
        _portal[id(c)] = r.json().get("portalId") if r.status_code == 200 else None
    portal = _portal[id(c)]
    return f"https://app.hubspot.com/contacts/{portal}/record/0-2/{id_}" if portal else None


if __name__ == "__main__":
    with cliente() as c:
        print("Propriedades criadas:", criar_propriedades(c) or "nenhuma (já existiam)")
