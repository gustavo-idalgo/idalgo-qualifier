"""F1. Busca os dados públicos de uma empresa pelo CNPJ (BrasilAPI)."""

import re
import time

import httpx

from . import http_util

from .modelo import Cnae, Empresa

URL = "https://brasilapi.com.br/api/cnpj/v1/{cnpj}"
TIMEOUT = 15.0
CACHE_SEGUNDOS = 24 * 3600
_cache: dict[str, tuple[float, "Empresa"]] = {}


class ErroBusca(Exception):
    """Erro de F1. `tipo` é "cnpj_invalido", "nao_encontrado" ou "fonte_indisponivel"."""

    def __init__(self, tipo: str, mensagem: str):
        super().__init__(mensagem)
        self.tipo = tipo


def limpar_cnpj(cnpj: str) -> str:
    return re.sub(r"\D", "", cnpj or "")


def cnpj_valido(cnpj: str) -> bool:
    """14 dígitos, não todos iguais, com os dois dígitos verificadores certos."""
    if len(cnpj) != 14 or not cnpj.isdigit() or len(set(cnpj)) == 1:
        return False
    pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos2 = [6] + pesos1

    def digito(base: str, pesos: list[int]) -> str:
        resto = sum(int(n) * p for n, p in zip(base, pesos)) % 11
        return "0" if resto < 2 else str(11 - resto)

    d1 = digito(cnpj[:12], pesos1)
    d2 = digito(cnpj[:12] + d1, pesos2)
    return cnpj[12:] == d1 + d2


def _cnae(codigo, descricao) -> Cnae | None:
    if codigo in (None, "", 0):
        return None
    return Cnae(str(codigo).zfill(7), descricao or None)


def para_empresa(dados: dict) -> Empresa:
    """Converte a resposta da fonte no modelo. Só os campos do design 4."""
    secundarios = tuple(
        c for c in (_cnae(s.get("codigo"), s.get("descricao")) for s in dados.get("cnaes_secundarios") or []) if c
    )
    capital = dados.get("capital_social")
    return Empresa(
        cnpj=limpar_cnpj(str(dados.get("cnpj", ""))),
        razao_social=dados.get("razao_social") or None,
        cnae_principal=_cnae(dados.get("cnae_fiscal"), dados.get("cnae_fiscal_descricao")),
        cnaes_secundarios=secundarios,
        porte=dados.get("porte") or None,
        capital_social=float(capital) if capital is not None else None,
        municipio=dados.get("municipio") or None,
        uf=dados.get("uf") or None,
        data_abertura=dados.get("data_inicio_atividade") or None,
        situacao=dados.get("descricao_situacao_cadastral") or None,
    )


def buscar_empresa(cnpj: str, client: httpx.Client | None = None) -> Empresa:
    numero = limpar_cnpj(cnpj)
    if not cnpj_valido(numero):
        raise ErroBusca("cnpj_invalido", f"CNPJ inválido: {cnpj!r}. Confira os 14 dígitos.")
    guardado = _cache.get(numero)
    if guardado and time.monotonic() - guardado[0] < CACHE_SEGUNDOS:
        return guardado[1]
    dono = client is None
    client = client or httpx.Client(timeout=TIMEOUT)
    try:
        resposta = http_util.pedir(client, "GET", URL.format(cnpj=numero))
    except httpx.HTTPError as e:
        raise ErroBusca("fonte_indisponivel", f"Fonte de dados indisponível ({type(e).__name__}). Tente de novo.") from e
    finally:
        if dono:
            client.close()
    if resposta.status_code == 404:
        raise ErroBusca("nao_encontrado", f"CNPJ {numero} não encontrado na fonte.")
    if resposta.status_code == 429:
        raise ErroBusca("fonte_indisponivel", "Fonte de dados limitou o uso (HTTP 429) mesmo depois de novas tentativas. Tente mais tarde.")
    if resposta.status_code != 200:
        raise ErroBusca("fonte_indisponivel", f"Fonte de dados respondeu com erro {resposta.status_code}.")
    empresa = para_empresa(resposta.json())
    _cache[numero] = (time.monotonic(), empresa)
    return empresa
