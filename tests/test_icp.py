from idalgo_qualifier.icp import pontuar
from idalgo_qualifier.modelo import Cnae, Empresa


def empresa(**kw):
    base = dict(
        cnpj="00000000000191",
        cnae_principal=Cnae("6499999"),
        porte="DEMAIS",
        capital_social=5_000_000,
        uf="SP",
        situacao="ATIVA",
    )
    base.update(kw)
    return Empresa(**base)


def pontos(r):
    return {c.criterio: c.pontos for c in r.criterios}


# Cenário: empresa dentro do ICP
def test_dentro_do_icp():
    r = pontuar(empresa())
    assert r.nota == 100 and r.qualificada and r.corte == 70
    assert pontos(r) == {"atividade": 40, "tamanho": 30, "regiao": 30}
    assert all(c.motivo for c in r.criterios)


# Cenário: empresa fora do ICP
def test_fora_do_icp():
    r = pontuar(empresa(cnae_principal=Cnae("4930202"), uf="BA"))
    assert not r.qualificada and r.nota < 70
    assert pontos(r)["atividade"] == 0 and pontos(r)["regiao"] == 0
    assert "fora do ICP" in r.criterios[0].motivo and "fora do Sudeste" in r.criterios[2].motivo


# Cenário: empresa inativa
def test_inativa_nao_qualifica_mesmo_perfeita():
    r = pontuar(empresa(situacao="BAIXADA"))
    assert r.nota == 0 and not r.qualificada
    assert "não está ativa" in r.criterios[0].motivo


# Cenário: dado faltando
def test_dado_faltando_soma_zero_e_avisa():
    r = pontuar(empresa(uf=None, porte=None))
    assert pontos(r)["regiao"] == 0 and "não disponível" in r.criterios[2].motivo
    assert pontos(r)["tamanho"] == 0 and "não disponível" in r.criterios[1].motivo


def test_software_com_financeiro_secundario_vale_30():
    r = pontuar(empresa(cnae_principal=Cnae("6201501"), cnaes_secundarios=(Cnae("6619399"),)))
    assert pontos(r)["atividade"] == 30 and r.nota == 90


def test_software_sem_financeiro_vale_zero():
    r = pontuar(empresa(cnae_principal=Cnae("6201501")))
    assert pontos(r)["atividade"] == 0


def test_seguros_fica_fora():
    assert pontos(pontuar(empresa(cnae_principal=Cnae("6511101"))))["atividade"] == 0


def test_capital_acima_do_teto_trava():
    r = pontuar(empresa(capital_social=120_000_000_000))
    assert r.nota == 0 and not r.qualificada
    assert "grande demais" in r.criterios[0].motivo


def test_capital_abaixo_do_piso_vale_zero():
    r = pontuar(empresa(capital_social=100_000))
    assert pontos(r)["tamanho"] == 0 and r.nota == 70 and r.qualificada


def test_porte_pequeno_vale_zero():
    assert pontos(pontuar(empresa(porte="MICRO EMPRESA")))["tamanho"] == 0


def test_corte_exato_qualifica():
    # 40 + 0 + 30 = 70
    r = pontuar(empresa(porte="EMPRESA DE PEQUENO PORTE"))
    assert r.nota == 70 and r.qualificada


def test_holding_nao_conta_como_financeira():
    r = pontuar(empresa(cnae_principal=Cnae("6202300"), cnaes_secundarios=(Cnae("6462000"),)))
    assert pontos(r)["atividade"] == 0
    assert pontos(pontuar(empresa(cnae_principal=Cnae("6462000"))))["atividade"] == 0
