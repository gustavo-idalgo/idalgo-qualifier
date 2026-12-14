from idalgo_qualifier.modelo import Cnae, Empresa


def test_cnae_divisao_e_formato():
    c = Cnae("6499999", "Outras atividades de serviços financeiros")
    assert c.divisao == "64"
    assert c.formatado == "6499-9/99"


def test_empresa_campos_ausentes_ficam_vazios():
    e = Empresa(cnpj="00000000000191")
    assert e.porte is None and e.capital_social is None and e.cnaes_secundarios == ()
