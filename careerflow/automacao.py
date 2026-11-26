from __future__ import annotations

from pathlib import Path

from .config import Settings
from .models import Profile
from .store import Store

CAMPOS = (
    ("nome", ("input[name*='nome' i]", "input[id*='nome' i]", "input[placeholder*='nome' i]"), "nome"),
    ("e-mail", ("input[type='email']", "input[name*='email' i]", "input[placeholder*='email' i]"), "email"),
    ("telefone", ("input[type='tel']", "input[name*='telefone' i]", "input[name*='celular' i]", "input[placeholder*='telefone' i]"), "telefone"),
    ("cidade", ("input[name*='cidade' i]", "input[placeholder*='cidade' i]"), "cidade"),
)


def preencher_formulario(pagina: object, perfil: Profile, curriculo: Path) -> list[str]:
    preenchidos: list[str] = []
    for rotulo, seletores, atributo in CAMPOS:
        valor = str(getattr(perfil, atributo, "") or "").strip()
        if not valor:
            continue
        for seletor in seletores:
            try:
                campo = pagina.locator(seletor).first
                if campo.count() and campo.is_visible():
                    campo.fill(valor)
                    preenchidos.append(rotulo)
                    break
            except Exception:
                continue

    arquivos = pagina.locator("input[type='file']")
    if arquivos.count() and curriculo.is_file():
        try:
            arquivos.first.set_input_files(str(curriculo))
            preenchidos.append("curriculo.pdf")
        except Exception:
            pass
    return preenchidos


def abrir_portais(settings: Settings, perfil: Profile, limite: int = 5) -> None:
    from playwright.sync_api import sync_playwright

    with Store(settings.db_path) as store:
        vagas = [
            vaga
            for vaga in store.listar_vagas()
            if vaga.status_site == "aberto" and vaga.canal.strip()
        ]
    vagas = vagas[:limite]
    if not vagas:
        print("Nenhuma vaga aberta com canal verificado.")
        return

    curriculo = Path(perfil.curriculo).expanduser() if perfil.curriculo else Path()
    perfil_navegador = settings.base_dir / "data" / "browser-profile"
    perfil_navegador.mkdir(parents=True, exist_ok=True)
    print(f"Portais a abrir: {len(vagas)}")
    with sync_playwright() as playwright:
        contexto = playwright.chromium.launch_persistent_context(
            user_data_dir=str(perfil_navegador),
            headless=False,
            viewport={"width": 1440, "height": 900},
        )
        for vaga in vagas:
            pagina = contexto.new_page()
            try:
                pagina.goto(vaga.canal, wait_until="domcontentloaded", timeout=45000)
                preenchidos = preencher_formulario(pagina, perfil, curriculo)
                print(f"[{vaga.empresa}] {pagina.title()}")
                print(f"  Preenchido: {', '.join(preenchidos) or 'nenhum campo automático'}")
                print("  Revise no navegador. Envie manualmente se estiver correto.")
                with Store(settings.db_path) as store:
                    store.registrar_evento(
                        vaga.id,
                        "portal_aberto",
                        f"{pagina.title()} | preenchido: {', '.join(preenchidos) or 'nenhum campo'}",
                    )
                input("  Enter para abrir a próxima vaga...")
                resposta = input("  Você enviou esta candidatura? [s/N]: ").strip().lower()
                enviou = resposta in {"s", "sim", "y", "yes"}
                with Store(settings.db_path) as store:
                    store.registrar_evento(
                        vaga.id,
                        "enviada_manual" if enviou else "nao_enviada",
                        "Envio confirmado no portal" if enviou else "Revisado sem envio",
                    )
                    if enviou:
                        candidatura = next(
                            (item for item in store.listar_candidaturas() if item.job_id == vaga.id),
                            None,
                        )
                        if candidatura:
                            store.atualizar_status(candidatura.id, "enviada_manual")
            except Exception as exc:
                print(f"[{vaga.empresa}] falha: {exc}")
            finally:
                pagina.close()
        contexto.close()
