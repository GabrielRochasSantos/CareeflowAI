from __future__ import annotations

import unicodedata
from datetime import date, datetime, timedelta

from .models import Job, MatchResult, Profile


def normalizar(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(char for char in decomposto if not unicodedata.combining(char)).lower()


def parse_data(valor: str | None) -> date | None:
    if not valor:
        return None
    texto = str(valor).strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


def dias_ate(valor: str | None, hoje: date | None = None) -> int | None:
    prazo = parse_data(valor)
    if prazo is None:
        return None
    return (prazo - (hoje or date.today())).days


class Matcher:
    def __init__(self, score_minimo: int = 35, hoje: date | None = None) -> None:
        self.score_minimo = score_minimo
        self.hoje = hoje or date.today()

    def avaliar(self, perfil: Profile, vaga: Job) -> MatchResult:
        pontos = 0
        motivos: list[str] = []
        texto_vaga = normalizar(
            " ".join([vaga.titulo, vaga.area, vaga.descricao, *vaga.requisitos])
        )

        habilidades = [normalizar(item) for item in perfil.competencias if item.strip()]
        combinadas = [item for item in habilidades if item and item in texto_vaga]
        if combinadas:
            ganho = min(30, len(combinadas) * 10)
            pontos += ganho
            motivos.append("Skills: " + ", ".join(combinadas[:4]))

        if vaga.area and normalizar(vaga.area) in {normalizar(item) for item in perfil.areas_interesse}:
            pontos += 15
            motivos.append("Área de interesse: " + vaga.area)

        if vaga.modalidade and normalizar(vaga.modalidade) in {normalizar(item) for item in perfil.modalidades}:
            pontos += 15
            motivos.append("Modalidade: " + vaga.modalidade)

        cidades = {normalizar(item) for item in perfil.cidades}
        if vaga.localidade and any(normalizar(item) in normalizar(vaga.localidade) for item in cidades):
            pontos += 15
            motivos.append("Local: " + vaga.localidade)

        if vaga.status_site == "fechado":
            pontos -= 50
            motivos.append("Site informa vaga encerrada")

        restante = dias_ate(vaga.prazo, self.hoje)
        if restante is None:
            pontos += 5
        elif restante < 0:
            pontos -= 40
            motivos.append("Prazo encerrado")
        elif restante <= 14:
            pontos += 10
            motivos.append(f"Prazo em {restante} dia(s)")

        publicada = parse_data(vaga.publicada)
        if publicada and 0 <= (self.hoje - publicada).days <= 30:
            pontos += 10
            motivos.append("Vaga recente")

        if vaga.bolsa:
            pontos += 5
            motivos.append("Bolsa informada: " + vaga.bolsa)

        score = max(0, min(100, pontos))
        return MatchResult(job=vaga, score=score, motivos=motivos)

    def selecionar(self, perfil: Profile, vagas: list[Job]) -> list[MatchResult]:
        resultados = [self.avaliar(perfil, vaga) for vaga in vagas]
        aptos = [item for item in resultados if item.score >= self.score_minimo]
        return sorted(aptos, key=lambda item: (-item.score, item.job.empresa))
