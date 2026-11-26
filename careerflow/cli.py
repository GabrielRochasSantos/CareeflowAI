from __future__ import annotations

import argparse
import json
from pathlib import Path

from .config import Settings
from .generator import gerar_mensagem
from .matcher import Matcher
from .models import Profile
from .search import SeedSource, SerpApiSource
from .sender import enviar_candidatura
from .store import Store


def carregar_perfil(settings: Settings) -> Profile:
    if not settings.perfil_path.exists():
        raise SystemExit(f"Perfil não encontrado: {settings.perfil_path}")
    return Profile.from_dict(json.loads(settings.perfil_path.read_text(encoding="utf-8")))


def comando_init(settings: Settings, args: argparse.Namespace) -> None:
    settings.perfil_path.parent.mkdir(parents=True, exist_ok=True)
    for arquivo in (settings.perfil_path, settings.vagas_path):
        if not arquivo.exists():
            raise SystemExit(f"Arquivo obrigatório ausente: {arquivo}")
    store = Store(settings.db_path)
    store.fechar()
    print("Inicializado.")
    print(f"Perfil: {settings.perfil_path}")
    print(f"Vagas: {settings.vagas_path}")
    print(f"Banco: {settings.db_path}")


def comando_buscar(settings: Settings, args: argparse.Namespace) -> None:
    perfil = carregar_perfil(settings)
    store = Store(settings.db_path)
    fontes = [SeedSource(settings.vagas_path)]
    if settings.serpapi_key:
        fontes.append(SerpApiSource(settings.serpapi_key))

    vagas: list = []
    for fonte in fontes:
        encontradas = fonte.search() if isinstance(fonte, SeedSource) else fonte.search(perfil)
        vagas.extend(encontradas)
        print(f"{type(fonte).__name__}: {len(encontradas)} vaga(s)")

    novas = store.salvar_vagas(vagas)
    matcher = Matcher(settings.score_minimo)
    resultados = matcher.selecionar(perfil, vagas)
    enfileiradas = 0
    for resultado in resultados:
        if store.candidatura_existe(resultado.job.id):
            continue
        assunto, corpo = gerar_mensagem(perfil, resultado, settings)
        store.enfileirar(resultado.job.id, assunto, corpo)
        enfileiradas += 1

    print(f"Vagas novas/atualizadas no banco: {novas}")
    print(f"Candidaturas enfileiradas: {enfileiradas}")
    print("Melhores correspondências:")
    for resultado in resultados[: args.limit]:
        print(
            f"  [{resultado.score:3d}] {resultado.job.empresa} | "
            f"{resultado.job.titulo} | {resultado.job.modalidade or '-'} | "
            f"{resultado.job.prazo or 'sem prazo'}"
        )
        if resultado.motivos:
            print("        " + "; ".join(resultado.motivos))
    store.fechar()


def comando_revisar(settings: Settings, args: argparse.Namespace) -> None:
    store = Store(settings.db_path)
    candidaturas = store.listar_candidaturas("aguardando")
    if not candidaturas:
        print("Nenhuma candidatura aguardando revisão.")
    for candidatura in candidaturas:
        print("-" * 70)
        print(f"ID: {candidatura.id}")
        print(f"Vaga: {candidatura.job_id}")
        print(f"Assunto: {candidatura.subject}")
        print(candidatura.body)
    store.fechar()


def comando_aprovar(settings: Settings, args: argparse.Namespace) -> None:
    store = Store(settings.db_path)
    if args.all and not args.yes:
        raise SystemExit("Use --yes para aprovar todas.")
    if args.all:
        alvos = store.listar_candidaturas("aguardando")
    elif args.id:
        alvos = [item for item in store.listar_candidaturas("aguardando") if item.id == args.id]
        if not alvos:
            raise SystemExit(f"Candidatura não encontrada: {args.id}")
    else:
        raise SystemExit("Informe --id ou --all.")

    for candidatura in alvos:
        store.atualizar_status(candidatura.id, "aprovada")
        store.registrar_evento(candidatura.job_id, "aprovada", "Candidatura aprovada para envio")
    print(f"Aprovadas: {len(alvos)}")
    store.fechar()


def comando_enviar(settings: Settings, args: argparse.Namespace) -> None:
    perfil = carregar_perfil(settings)
    store = Store(settings.db_path)
    limite = min(settings.max_per_run, perfil.max_envios_por_dia, args.limit)
    candidaturas = store.listar_candidaturas("aprovada")[:limite]
    vagas = {vaga.id: vaga for vaga in store.listar_vagas()}

    if not candidaturas:
        print("Nenhuma candidatura aprovada.")
    if settings.dry_run:
        print("Modo simulação ativo: nada será enviado por e-mail.")

    enviadas = 0
    for candidatura in candidaturas:
        vaga = vagas.get(candidatura.job_id)
        if vaga is None:
            store.atualizar_status(candidatura.id, "erro", "Vaga não encontrada")
            continue
        status, detalhe = enviar_candidatura(perfil, vaga, candidatura, settings)
        store.atualizar_status(candidatura.id, status, detalhe)
        store.registrar_evento(candidatura.job_id, status, detalhe)
        print(f"{candidatura.id}: {status} - {detalhe}")
        if status in {"enviada", "simulada"}:
            enviadas += 1

    print(f"Processadas: {enviadas}")
    store.fechar()


def comando_status(settings: Settings, args: argparse.Namespace) -> None:
    store = Store(settings.db_path)
    totais = store.contendores()
    print(f"Vagas no banco: {len(store.listar_vagas())}")
    for status, total in sorted(totais.items()):
        print(f"{status}: {total}")
    if not totais:
        print("candidaturas: 0")
    store.fechar()


def comando_run(settings: Settings, args: argparse.Namespace) -> None:
    comando_buscar(settings, args)
    if args.send:
        comando_enviar(settings, args)
    else:
        comando_status(settings, args)


def comando_pdf(settings: Settings, args: argparse.Namespace) -> None:
    from .pdf import gerar_pdf

    destino = Path(args.saida).expanduser() if args.saida else settings.base_dir / "data" / "curriculo.pdf"
    origem = settings.base_dir / "data" / "curriculo.md"
    caminho = gerar_pdf(origem, destino)
    print(f"PDF gerado: {caminho}")


def comando_candidatar(settings: Settings, args: argparse.Namespace) -> None:
    from .automacao import abrir_portais

    perfil = carregar_perfil(settings)
    abrir_portais(settings, perfil, args.limite)


def comando_email_teste(settings: Settings, args: argparse.Namespace) -> None:
    from .notificacao import enviar_teste

    perfil = carregar_perfil(settings)
    status, detalhe = enviar_teste(settings, perfil)
    print(f"{status}: {detalhe}")


def comando_web(settings: Settings, args: argparse.Namespace) -> None:
    from .web import servir

    with Store(settings.db_path) as store:
        vazio = not store.listar_vagas()
    if vazio:
        comando_init(settings, args)
        comando_buscar(settings, argparse.Namespace(limit=10))
    servir(settings, host=args.host, port=args.port, abrir=args.abrir)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="careerflow",
        description="Busca estágios, monta candidaturas e envia com aprovação.",
    )
    subparsers = parser.add_subparsers(dest="comando", required=True)

    subparsers.add_parser("init", help="valida arquivos e cria o banco").set_defaults(func=comando_init)

    busca = subparsers.add_parser("buscar", help="busca vagas e enfileira candidaturas")
    busca.add_argument("--limit", type=int, default=10)
    busca.set_defaults(func=comando_buscar)

    subparsers.add_parser("revisar", help="mostra candidaturas aguardando").set_defaults(func=comando_revisar)

    aprovar = subparsers.add_parser("aprovar", help="aprova candidaturas")
    aprovar.add_argument("--id")
    aprovar.add_argument("--all", action="store_true")
    aprovar.add_argument("--yes", action="store_true")
    aprovar.set_defaults(func=comando_aprovar)

    envio = subparsers.add_parser("enviar", help="envia aprovadas")
    envio.add_argument("--limit", type=int, default=10)
    envio.set_defaults(func=comando_enviar)

    subparsers.add_parser("status", help="resumo do banco").set_defaults(func=comando_status)

    candidatar = subparsers.add_parser("candidatar", help="abre e preenche os portais verificados")
    candidatar.add_argument("--limite", type=int, default=5)
    candidatar.set_defaults(func=comando_candidatar)

    subparsers.add_parser("email-teste", help="envia um teste para o seu e-mail").set_defaults(
        func=comando_email_teste
    )

    web = subparsers.add_parser("web", help="abre um painel local no navegador")
    web.add_argument("--host", default="127.0.0.1")
    web.add_argument("--port", type=int, default=8000)
    web.add_argument("--abrir", action="store_true", help="abre o navegador automaticamente")
    web.set_defaults(func=comando_web)

    pdf = subparsers.add_parser("pdf", help="gera o PDF do currículo")
    pdf.add_argument("--saida")
    pdf.set_defaults(func=comando_pdf)

    execucao = subparsers.add_parser("run", help="busca, gera e opcionalmente envia")
    execucao.add_argument("--limit", type=int, default=10)
    execucao.add_argument("--send", action="store_true")
    execucao.set_defaults(func=comando_run)

    return parser


def main() -> None:
    parser = construir_parser()
    args = parser.parse_args()
    settings = Settings.load()
    args.func(settings, args)
