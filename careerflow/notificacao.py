from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

from .config import Settings
from .models import Profile
from .store import Store


def mensagem_teste(settings: Settings, perfil: Profile) -> EmailMessage:
    with Store(settings.db_path) as store:
        total_vagas = len(store.listar_vagas())
        totais = store.contendores()

    resumo = "\n".join(
        f"- {status}: {total}" for status, total in sorted(totais.items())
    ) or "- nenhuma candidatura registrada"
    corpo = f"""Olá, {perfil.nome}.

Este é um e-mail de teste do CareerFlow AI.

Destinatário: {perfil.email}
Remetente configurado: {settings.mail_from or perfil.email}
Modo do sistema: {'simulação' if settings.dry_run else 'envio real'}

Resumo do painel:
{resumo}
Vagas no banco: {total_vagas}

Se esta mensagem chegou à sua caixa de entrada, o SMTP está funcionando.
"""
    mensagem = EmailMessage()
    mensagem["Subject"] = "CareerFlow AI — teste de envio"
    mensagem["From"] = settings.mail_from or perfil.email
    mensagem["To"] = perfil.email
    mensagem.set_content(corpo)

    curriculo = Path(perfil.curriculo).expanduser() if perfil.curriculo else Path()
    if curriculo.is_file():
        mensagem.add_attachment(
            curriculo.read_bytes(),
            maintype="application",
            subtype="pdf",
            filename=curriculo.name,
        )
    return mensagem


def enviar_teste(settings: Settings, perfil: Profile) -> tuple[str, str]:
    mensagem = mensagem_teste(settings, perfil)
    if not (settings.smtp_host and settings.smtp_user and settings.smtp_password):
        settings.outbox_path.mkdir(parents=True, exist_ok=True)
        destino = settings.outbox_path / "teste-email.eml"
        destino.write_bytes(mensagem.as_bytes())
        return "previa", f"SMTP não configurado. Prévia salva em {destino}"

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as servidor:
            servidor.starttls()
            servidor.login(settings.smtp_user, settings.smtp_password)
            servidor.send_message(mensagem)
        return "enviado", f"Enviado para {perfil.email}"
    except Exception as exc:
        return "erro", str(exc)
