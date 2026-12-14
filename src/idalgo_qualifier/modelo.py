"""Modelo de dados do idalgo-qualifier (design 3).

Campos que a fonte não traz ficam None e nunca são preenchidos com chute (R2).
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Cnae:
    codigo: str  # 7 dígitos, ex.: "6499999"
    descricao: str | None = None

    @property
    def divisao(self) -> str:
        """Os 2 primeiros dígitos, ex.: "64"."""
        return self.codigo[:2]

    @property
    def formatado(self) -> str:
        """Ex.: "6499-9/99"."""
        c = self.codigo
        return f"{c[:4]}-{c[4]}/{c[5:]}" if len(c) == 7 else c


@dataclass(frozen=True)
class Empresa:
    cnpj: str  # 14 dígitos
    razao_social: str | None = None
    cnae_principal: Cnae | None = None
    cnaes_secundarios: tuple[Cnae, ...] = ()
    porte: str | None = None
    capital_social: float | None = None
    municipio: str | None = None
    uf: str | None = None
    data_abertura: str | None = None  # AAAA-MM-DD
    situacao: str | None = None


@dataclass(frozen=True)
class Criterio:
    nome: str
    pontos_possiveis: int
    regra: str


@dataclass(frozen=True)
class ResultadoCriterio:
    criterio: str
    pontos: int
    motivo: str


@dataclass(frozen=True)
class Resultado:
    cnpj: str
    nota: int  # 0 a 100
    qualificada: bool
    corte: int
    criterios: tuple[ResultadoCriterio, ...] = field(default_factory=tuple)
