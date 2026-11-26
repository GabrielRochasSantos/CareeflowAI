from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Formacao:
    instituicao: str
    curso: str
    status: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Formacao":
        return cls(
            instituicao=str(data.get("instituicao", "")),
            curso=str(data.get("curso", "")),
            status=str(data.get("status", "")),
        )


@dataclass
class Experiencia:
    empresa: str
    cargo: str
    periodo: str = ""
    atividades: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Experiencia":
        return cls(
            empresa=str(data.get("empresa", "")),
            cargo=str(data.get("cargo", "")),
            periodo=str(data.get("periodo", "")),
            atividades=[str(item) for item in data.get("atividades", [])],
        )


@dataclass
class Projeto:
    nome: str
    periodo: str = ""
    descricao: str = ""
    tecnologias: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Projeto":
        return cls(
            nome=str(data.get("nome", "")),
            periodo=str(data.get("periodo", "")),
            descricao=str(data.get("descricao", "")),
            tecnologias=[str(item) for item in data.get("tecnologias", [])],
        )


@dataclass
class Profile:
    nome: str
    email: str
    telefone: str = ""
    cidade: str = "São Paulo"
    resumo: str = ""
    objetivo: str = ""
    formacao: list[Formacao] = field(default_factory=list)
    experiencias: list[Experiencia] = field(default_factory=list)
    projetos: list[Projeto] = field(default_factory=list)
    competencias: list[str] = field(default_factory=list)
    areas_interesse: list[str] = field(default_factory=list)
    modalidades: list[str] = field(default_factory=lambda: ["Presencial", "Híbrido"])
    cidades: list[str] = field(default_factory=lambda: ["São Paulo"])
    previsao_formatura: str | None = None
    nivel_ingles: str = "básico"
    curriculo: str = ""
    max_envios_por_dia: int = 10

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Profile":
        return cls(
            nome=str(data.get("nome", "")),
            email=str(data.get("email", "")),
            telefone=str(data.get("telefone", "")),
            cidade=str(data.get("cidade", "São Paulo")),
            resumo=str(data.get("resumo", "")),
            objetivo=str(data.get("objetivo", "")),
            formacao=[Formacao.from_dict(item) for item in data.get("formacao", [])],
            experiencias=[Experiencia.from_dict(item) for item in data.get("experiencias", [])],
            projetos=[Projeto.from_dict(item) for item in data.get("projetos", [])],
            competencias=[str(item) for item in data.get("competencias", [])],
            areas_interesse=[str(item) for item in data.get("areas_interesse", [])],
            modalidades=[str(item) for item in data.get("modalidades", ["Presencial", "Híbrido"])],
            cidades=[str(item) for item in data.get("cidades", ["São Paulo"])],
            previsao_formatura=data.get("previsao_formatura"),
            nivel_ingles=str(data.get("nivel_ingles", "básico")),
            curriculo=str(data.get("curriculo", "")),
            max_envios_por_dia=int(data.get("max_envios_por_dia", 10)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Job:
    id: str
    empresa: str
    titulo: str
    area: str = ""
    localidade: str = ""
    modalidade: str = ""
    prazo: str | None = None
    bolsa: str = ""
    requisitos: list[str] = field(default_factory=list)
    descricao: str = ""
    email: str = ""
    canal: str = ""
    email_real: str = ""
    status_site: str = ""
    link: str = ""
    fonte: str = ""
    publicada: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Job":
        return cls(
            id=str(data.get("id", "")),
            empresa=str(data.get("empresa", "")),
            titulo=str(data.get("titulo", "")),
            area=str(data.get("area", "")),
            localidade=str(data.get("localidade", "")),
            modalidade=str(data.get("modalidade", "")),
            prazo=data.get("prazo"),
            bolsa=str(data.get("bolsa", "")),
            requisitos=[str(item) for item in data.get("requisitos", [])],
            descricao=str(data.get("descricao", "")),
            email=str(data.get("email", "")),
            canal=str(data.get("canal", "")),
            email_real=str(data.get("email_real", "")),
            status_site=str(data.get("status_site", "")),
            link=str(data.get("link", "")),
            fonte=str(data.get("fonte", "")),
            publicada=str(data.get("publicada", "")),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MatchResult:
    job: Job
    score: int
    motivos: list[str] = field(default_factory=list)


@dataclass
class Application:
    id: str
    job_id: str
    status: str
    subject: str
    body: str
    created_at: str
    sent_at: str | None = None
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
