from __future__ import annotations

import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path

from .matcher import normalizar
from .models import Job, Profile


class SeedSource:
    def __init__(self, path: Path) -> None:
        self.path = path

    def search(self) -> list[Job]:
        if not self.path.exists():
            return []
        dados = json.loads(self.path.read_text(encoding="utf-8"))
        return [Job.from_dict(item) for item in dados]


class SerpApiSource:
    endpoint = "https://serpapi.com/search.json"

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def _consulta(self, perfil: Profile) -> str:
        termos = perfil.competencias[:4] or ["estágio"]
        return (
            f"estágio São Paulo presencial OR híbrido "
            f"{' '.join(termos)}"
        )

    def search(self, perfil: Profile) -> list[Job]:
        if not self.api_key:
            return []
        parametros = urllib.parse.urlencode(
            {
                "engine": "google",
                "q": self._consulta(perfil),
                "api_key": self.api_key,
                "hl": "pt-br",
                "gl": "br",
                "num": "20",
            }
        )
        requisicao = urllib.request.Request(
            f"{self.endpoint}?{parametros}",
            headers={"User-Agent": "CareerFlowAI/1.0"},
        )
        with urllib.request.urlopen(requisicao, timeout=20) as resposta:
            dados = json.loads(resposta.read().decode("utf-8"))

        vagas: list[Job] = []
        for resultado in dados.get("organic_results", []):
            link = str(resultado.get("link", ""))
            titulo = str(resultado.get("title", ""))
            if not link or not titulo:
                continue
            texto = normalizar(f"{titulo} {resultado.get('snippet', '')}")
            modalidade = "Híbrido" if "hibrido" in texto else "Presencial" if "presencial" in texto else ""
            area = "Tecnologia" if any(item in texto for item in ("java", "python", "sql", "dev", "ti")) else "Corporativo"
            identificador = hashlib.sha1(link.encode("utf-8")).hexdigest()[:12]
            vagas.append(
                Job(
                    id=f"serp-{identificador}",
                    empresa=titulo.split(" at ")[-1].split(" - ")[-1].strip()[:80],
                    titulo=titulo[:120],
                    area=area,
                    localidade="São Paulo",
                    modalidade=modalidade,
                    descricao=str(resultado.get("snippet", "")),
                    link=link,
                    fonte="serpapi",
                )
            )
        return vagas
