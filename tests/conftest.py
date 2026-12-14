import pytest

from idalgo_qualifier import crm, http_util, receita


@pytest.fixture(autouse=True)
def sem_espera_e_sem_cache(monkeypatch):
    esperas = []
    monkeypatch.setattr(http_util, "dormir", esperas.append)
    receita._cache.clear()
    crm._portal.clear()
    yield esperas
