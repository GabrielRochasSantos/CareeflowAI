from __future__ import annotations

import smtplib
import time
from email.message import EmailMessage
from pathlib import Path

from .config import Settings
from .models import Application, Job, Profile


def construir_mensagem(
    perfil: Profile, vaga: Job, candidatura: Application, settings: Settings
) -> EmailMessage:
    mensagem = EmailMessage()
    mensagem["Subject"] = candidatura.subject
    mensagem["From"] = settings.mail_from or perfil.email
    mensagem["To"] = vaga.email or "vaga@example.com"
    mensagem.set_content(candidatura.body + "\n")

    caminho = Path(perfil.curriculo).expanduser() if perfil.curriculo else Path()
    if caminho.exists() and caminho.is_file():
        dados = caminho.read_bytes()
        sufixo = caminho.suffix.lower()
        if sufixo == ".pdf":
            tipo = ("application", "pdf")
        elif sufixo in {".docx", ".doc"}:
            tipo = ("application", "vnd.openxmlformats-officedocument.wordprocessingml.document")
        elif sufixo in {".md", ".txt"}:
            tipo = ("text", "plain")
        else:
            tipo = ("application", "octet-stream")
        mensagem.add_attachment(
            dados,
            maintype=tipo[0],
            subtype=tipo[1],
            filename=caminho.name,
        )
    return mensagem


def enviar_candidatura(
    perfil: Profile,
    vaga: Job,
    candidatura: Application,
    settings: Settings,
) -> tuple[str, str]:
    mensagem = construir_mensagem(perfil, vaga, candidatura, settings)

    if settings.dry_run:
        settings.outbox_path.mkdir(parents=True, exist_ok=True)
        destino = settings.outbox_path / f"{candidatura.id}.eml"
        destino.write_bytes(mensagem.as_bytes())
        return "simulada", f"Prévia salva em {destino}"

    if not vaga.email:
        return "erro", "E-mail da vaga não informado"
    if not (settings.smtp_host and settings.smtp_user and settings.smtp_password):
        return "erro", "SMTP não configurado no .env"

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as servidor:
            servidor.starttls()
            servidor.login(settings.smtp_user, settings.smtp_password)
            servidor.send_message(mensagem)
        if settings.pause_entre_envios > 0:
            time.sleep(settings.pause_entre_envios)
        return "enviada", "Enviada com sucesso"
    except Exception as exc:
        return "erro", str(exc)
