from __future__ import annotations

import json
import urllib.request

from .config import Settings
from .matcher import MatchResult
from .models import Profile


def renderizar_template(perfil: Profile, match: MatchResult) -> tuple[str, str]:
    vaga = match.job
    skills = [item for item in perfil.competencias if item.strip()][:5]
    lista_skills = ", ".join(skills) if skills else "lógica de programação e vontade de aprender"
    modalidade = vaga.modalidade or "híbrido/presencial"
    local = vaga.localidade or perfil.cidade
    motivos = "; ".join(match.motivos[:3]) or "perfil alinhado à vaga"
    projeto = perfil.projetos[0] if perfil.projetos else None
    trecho_projeto = ""
    if projeto:
        tecnologias = ", ".join(projeto.tecnologias[:4])
        trecho_projeto = (
            f"Também desenvolvi o projeto {projeto.nome}"
            + (f" com {tecnologias}" if tecnologias else "")
            + ".\n\n"
        )

    assunto = f"Estágio - {vaga.titulo} - {perfil.nome}"
    corpo = (
        f"Olá, time de {vaga.empresa}!\n\n"
        f"Vi a oportunidade '{vaga.titulo}' e gostaria de me candidatar. "
        f"Sou {perfil.nome}, estudante de Análise e Desenvolvimento de Sistemas "
        f"e tenho conhecimento em {lista_skills}.\n\n"
        + trecho_projeto
        + f"Tenho disponibilidade para estagiar no modelo {modalidade} em {local}, "
        f"com dedicação e vontade de aprender na prática. "
        f"Meu perfil tem aderência a esta vaga porque: {motivos}.\n\n"
        f"Segue meu currículo em anexo. Fico à disposição para conversar.\n\n"
        f"Atenciosamente,\n{perfil.nome}\n{perfil.email}\n{perfil.telefone}".rstrip()
    )
    return assunto, corpo


def _gerar_com_llm(perfil: Profile, match: MatchResult, settings: Settings) -> tuple[str, str]:
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    prompt = (
        "Você escreve candidaturas curtas e profissionais em português do Brasil. "
        "Não invente experiências. Responda apenas com JSON contendo subject e body. "
        f"Candidato: {perfil.nome}. Competências: {', '.join(perfil.competencias)}. "
        f"Vaga: {match.job.titulo} na {match.job.empresa}. "
        f"Requisitos: {', '.join(match.job.requisitos)}. "
        f"Modalidade: {match.job.modalidade}. Local: {match.job.localidade}."
    )
    payload = json.dumps(
        {
            "model": settings.llm_model,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": "Gere a mensagem de candidatura agora."},
            ],
            "temperature": 0.4,
        }
    ).encode("utf-8")
    requisicao = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.llm_api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(requisicao, timeout=30) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))
    conteudo = dados["choices"][0]["message"]["content"].strip()
    if conteudo.startswith("```"):
        conteudo = conteudo.strip("`")
        if conteudo.lower().startswith("json"):
            conteudo = conteudo[4:].strip()
    objeto = json.loads(conteudo)
    return str(objeto["subject"]), str(objeto["body"])


def gerar_mensagem(perfil: Profile, match: MatchResult, settings: Settings) -> tuple[str, str]:
    if settings.llm_api_key:
        try:
            return _gerar_com_llm(perfil, match, settings)
        except Exception:
            pass
    return renderizar_template(perfil, match)
