import json
from pathlib import Path

import httpx
import pytest

from idalgo_qualifier.receita import ErroBusca, buscar_empresa, cnpj_valido

RESP = Path(__file__).parent / "respostas"
BB = json.loads((RESP / "brasilapi_00000000000191.json").read_text(encoding="utf-8"))
NAO = json.loads((RESP / "brasilapi_404.json").read_text(encoding="utf-8"))


def cliente(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


# Cenário: CNPJ válido de empresa existente
def test_cnpj_valido_traz_os_campos():
    chamadas = []

    def h(req):
        chamadas.append(str(req.url))
        return httpx.Response(200, json=BB)

    e = buscar_empresa("00.000.000/0001-91", client=cliente(h))
    assert chamadas == ["https://brasilapi.com.br/api/cnpj/v1/00000000000191"]
    assert e.razao_social == "BANCO DO BRASIL SA"
    assert e.cnae_principal.codigo == "6422100"
    assert e.cnaes_secundarios[0].codigo == "6499999"
    assert e.porte == "DEMAIS"
    assert e.capital_social == 120000000000
    assert (e.municipio, e.uf) == ("BRASILIA", "DF")
    assert e.data_abertura == "1966-08-01"
    assert e.situacao == "ATIVA"


# Cenário: CNPJ com formato inválido
@pytest.mark.parametrize("cnpj", ["123", "00000000000190", "11111111111111", ""])
def test_cnpj_invalido_nao_consulta_a_fonte(cnpj):
    def h(req):
        raise AssertionError("não deveria consultar")

    with pytest.raises(ErroBusca) as e:
        buscar_empresa(cnpj, client=cliente(h))
    assert e.value.tipo == "cnpj_invalido"


# Cenário: CNPJ não encontrado ou fonte fora do ar
def test_nao_encontrado():
    with pytest.raises(ErroBusca) as e:
        buscar_empresa("99999999000191", client=cliente(lambda r: httpx.Response(404, json=NAO)))
    assert e.value.tipo == "nao_encontrado"


@pytest.mark.parametrize(
    "handler",
    [lambda r: httpx.Response(503), lambda r: (_ for _ in ()).throw(httpx.ConnectTimeout("lento"))],
)
def test_fonte_indisponivel(handler):
    with pytest.raises(ErroBusca) as e:
        buscar_empresa("00000000000191", client=cliente(handler))
    assert e.value.tipo == "fonte_indisponivel"


def test_validacao_de_digitos():
    assert cnpj_valido("00000000000191")
    assert not cnpj_valido("00000000000192")
