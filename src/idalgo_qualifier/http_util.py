"""Novas tentativas para chamadas HTTP (R7, design 6a)."""

import time

import httpx

TENTATIVAS = 3
ESPERAS = [1, 2, 4]
dormir = time.sleep  # trocado nos testes


def _espera(resposta: httpx.Response | None, i: int) -> float:
    if resposta is not None:
        valor = resposta.headers.get("Retry-After")
        if valor and valor.isdigit():
            return min(float(valor), 30.0)
    return ESPERAS[min(i, len(ESPERAS) - 1)]


def pedir(client: httpx.Client, metodo: str, url: str, **kw) -> httpx.Response:
    """Faz o pedido; em 429, 5xx ou erro de rede, tenta de novo até TENTATIVAS vezes.

    Devolve a última resposta; se a última tentativa for erro de rede, repassa o erro.
    """
    for i in range(TENTATIVAS):
        try:
            r = client.request(metodo, url, **kw)
        except httpx.HTTPError:
            if i == TENTATIVAS - 1:
                raise
            dormir(_espera(None, i))
            continue
        if (r.status_code == 429 or r.status_code >= 500) and i < TENTATIVAS - 1:
            dormir(_espera(r, i))
            continue
        return r
    return r
