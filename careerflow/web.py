from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from .config import Settings
from .matcher import Matcher
from .models import Profile
from .store import Store


def _e(valor: object) -> str:
    return html.escape(str(valor or ""))


def _carregar_perfil(settings: Settings) -> Profile:
    return Profile.from_dict(json.loads(settings.perfil_path.read_text(encoding="utf-8")))


def pagina_html(settings: Settings, titulo: str, conteudo: str, secao: str = "painel") -> str:
    modo = "Simulação · nada sai do computador" if settings.dry_run else "Envio real · SMTP ativo"
    classe = "simulacao" if settings.dry_run else "real"
    env_presente = "carregado" if (settings.base_dir / ".env").exists() else "padrão (sem .env)"
    perfil = _carregar_perfil(settings)
    itens_nav = (
        ("painel", "/", "Painel"),
        ("pdf", "/pdf", "Currículo PDF"),
        ("curriculo", "/curriculo", "Currículo HTML"),
        ("emails", "/emails", "Prévias de e-mail"),
    )
    nav_partes = []
    for chave, url, rotulo in itens_nav:
        ativo = chave == secao
        classe_nav = "ativo" if ativo else ""
        atual = ' aria-current="page"' if ativo else ""
        nav_partes.append(
            f'<a class="{classe_nav}" href="{url}"{atual}>{_e(rotulo)}</a>'
        )
    nav = "".join(nav_partes)
    return f"""<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,">
<title>{_e(titulo)}</title>
<style>
:root {{ --bg:#080e19; --card:#0f1a2c; --linha:#1e293b; --texto:#e2e8f0; --muted:#94a3b8; --accent:#38bdf8; }}
* {{ box-sizing:border-box; }}
html {{ color-scheme:dark; }}
body {{ font-family:"Segoe UI",Inter,Arial,sans-serif; margin:0; background:radial-gradient(circle at 85% 0%,#10233d 0,#080e19 45%); color:var(--texto); min-height:100vh; }}
::-webkit-scrollbar {{ width:10px; height:10px; }}
::-webkit-scrollbar-track {{ background:#080e19; }}
::-webkit-scrollbar-thumb {{ background:#243449; border-radius:8px; }}
a {{ color:#7dd3fc; text-decoration:none; }}
a:hover {{ text-decoration:underline; }}
.layout {{ display:flex; min-height:100vh; }}
.sidebar {{ width:246px; flex-shrink:0; background:linear-gradient(180deg,#060b15,#0a1322); border-right:1px solid #16233a; color:#94a3b8; padding:24px 16px; display:flex; flex-direction:column; }}
.brand {{ display:flex; align-items:center; gap:11px; color:#f8fafc; font-size:17px; font-weight:700; margin:0 8px 34px; }}
.brand-mark {{ width:36px; height:36px; border-radius:11px; background:linear-gradient(135deg,#38bdf8,#6366f1); display:grid; place-items:center; color:#fff; font-size:13px; letter-spacing:.04em; box-shadow:0 6px 18px #38bdf833; }}
.nav {{ display:flex; flex-direction:column; gap:6px; }}
.nav a {{ color:#94a3b8; padding:11px 13px; border-radius:9px; font-size:13px; font-weight:600; }}
.nav a:hover {{ background:#132238; color:#fff; text-decoration:none; }}
.nav a.ativo {{ background:linear-gradient(90deg,#132238,#0f1a2c); color:#f8fafc; box-shadow:inset 3px 0 #38bdf8; }}
.sidebar-foot {{ margin-top:auto; padding:12px 10px 0; border-top:1px solid #16233a; font-size:11px; color:#64748b; line-height:1.6; }}
.content {{ flex:1; min-width:0; }}
.topbar {{ background:#0b1424cc; backdrop-filter:blur(10px); border-bottom:1px solid var(--linha); padding:14px 32px; display:flex; justify-content:space-between; align-items:center; gap:16px; }}
.perfil-topo {{ display:flex; align-items:center; gap:13px; }}
.foto {{ width:48px; height:48px; border-radius:15px; object-fit:cover; border:2px solid #38bdf8; box-shadow:0 0 0 4px #38bdf81a,0 8px 20px #0008; }}
.topbar h1 {{ margin:0; font-size:19px; letter-spacing:-.01em; color:#f8fafc; }}
.topbar small {{ color:var(--muted); font-size:12px; }}
.pill {{ border-radius:999px; padding:7px 13px; font-size:11px; font-weight:800; white-space:nowrap; }}
.pill.simulacao {{ background:#052e2b; color:#6ee7b7; border:1px solid #065f46; }}
.pill.real {{ background:#450a0a; color:#fca5a5; border:1px solid #7f1d1d; }}
main {{ padding:28px 32px 40px; max-width:1440px; }}
.banner {{ background:linear-gradient(135deg,#0f2942,#1e1b4b); border:1px solid #1e3a5f; border-radius:14px; padding:18px 22px; margin-bottom:24px; display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:16px; box-shadow:0 12px 30px #0006; }}
.banner .rotulo {{ font-size:10px; letter-spacing:.09em; text-transform:uppercase; color:#7dd3fc; font-weight:800; }}
.banner .valor {{ font-size:13px; font-weight:700; margin-top:5px; word-break:break-all; color:#f1f5f9; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(148px,1fr)); gap:14px; margin-bottom:24px; }}
.card {{ background:var(--card); border:1px solid var(--linha); border-radius:14px; padding:16px 18px; box-shadow:0 8px 22px #0005; }}
.card .label {{ font-size:10px; letter-spacing:.09em; text-transform:uppercase; color:var(--muted); font-weight:800; }}
.card .numero {{ font-size:29px; font-weight:750; margin-top:7px; letter-spacing:-.03em; color:#f8fafc; }}
.card .detalhe {{ font-size:11px; color:#64748b; margin-top:3px; }}
.panel {{ background:var(--card); border:1px solid var(--linha); border-radius:14px; box-shadow:0 8px 22px #0005; overflow:hidden; margin-bottom:24px; }}
.panel-head {{ padding:17px 20px; border-bottom:1px solid var(--linha); display:flex; justify-content:space-between; align-items:center; gap:16px; flex-wrap:wrap; }}
.panel-head h2 {{ margin:0; font-size:16px; color:#f8fafc; }}
.panel-head p {{ margin:4px 0 0; font-size:12px; color:var(--muted); }}
.filtro {{ background:#0b1220; border:1px solid #334155; border-radius:9px; padding:9px 12px; font-size:13px; min-width:240px; outline:none; color:#e2e8f0; }}
.filtro::placeholder {{ color:#64748b; }}
.filtro:focus {{ border-color:#38bdf8; box-shadow:0 0 0 3px #38bdf82e; }}
.table-wrap {{ overflow-x:auto; }}
table {{ width:100%; border-collapse:collapse; }}
th {{ background:#0c1729; font-size:10px; text-transform:uppercase; letter-spacing:.07em; color:#7dd3fc; }}
th,td {{ padding:12px 16px; border-bottom:1px solid #1b2940; text-align:left; vertical-align:middle; font-size:13px; }}
tbody tr:last-child td {{ border-bottom:0; }}
tbody tr:hover {{ background:#132238; }}
.empresa {{ font-weight:700; color:#f8fafc; }}
.sub {{ color:var(--muted); font-size:12px; margin-top:3px; }}
.score {{ display:flex; align-items:center; gap:9px; font-weight:800; }}
.barra {{ width:58px; height:6px; background:#1e293b; border-radius:99px; overflow:hidden; }}
.barra span {{ display:block; height:100%; background:linear-gradient(90deg,#0ea5e9,#6366f1); }}
.badge {{ border-radius:999px; padding:4px 10px; font-size:11px; font-weight:800; white-space:nowrap; display:inline-block; }}
.aguardando {{ background:#422006; color:#fcd34d; }}
.aprovada {{ background:#1e3a8a; color:#bfdbfe; }}
.simulada,.enviada,.enviada_manual {{ background:#14532d; color:#bbf7d0; }}
.erro {{ background:#7f1d1d; color:#fecaca; }}
.sem-status {{ background:#1e293b; color:#94a3b8; }}
.aberto {{ background:#064e3b; color:#a7f3d0; }}
.fechado {{ background:#7f1d1d; color:#fecaca; }}
.confirmar {{ background:#422006; color:#fcd34d; }}
.sem {{ color:#fca5a5; font-size:12px; }}
.timeline {{ list-style:none; padding:0; margin:0; }}
.timeline li {{ border-left:2px solid #1e3a5f; padding:0 0 18px 18px; position:relative; }}
.timeline li:last-child {{ border-left-color:transparent; padding-bottom:0; }}
.timeline li::before {{ content:""; position:absolute; left:-6px; top:4px; width:10px; height:10px; border-radius:50%; background:#38bdf8; box-shadow:0 0 0 4px #38bdf822; }}
.timeline .hora {{ font-size:11px; color:#64748b; }}
.timeline .detalhe {{ font-size:12px; color:#94a3b8; margin-top:4px; word-break:break-word; }}
.atividade {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:10px; }}
.atividade-item {{ background:#0b1220; border:1px solid #1b2940; border-radius:10px; padding:12px 14px; }}
.atividade-item .empresa {{ font-size:13px; }}
.atualizacao {{ font-size:11px; color:#64748b; }}
pre {{ white-space:pre-wrap; background:#080e19; border:1px solid var(--linha); border-radius:10px; padding:18px; font-size:13px; margin:0; color:#cbd5e1; }}
.acoes {{ display:flex; gap:10px; flex-wrap:wrap; }}
.btn {{ display:inline-flex; align-items:center; border-radius:9px; padding:9px 15px; font-size:13px; font-weight:700; background:linear-gradient(135deg,#0ea5e9,#6366f1); color:#fff; }}
.btn:hover {{ text-decoration:none; opacity:.92; }}
.btn.secundario {{ background:#111d31; color:#e2e8f0; border:1px solid #334155; }}
@media (max-width:860px) {{ .layout {{ display:block; }} .sidebar {{ width:auto; padding:16px; }} .brand {{ margin-bottom:16px; }} .nav {{ flex-direction:row; overflow-x:auto; }} .sidebar-foot {{ display:none; }} .topbar,main {{ padding-left:18px; padding-right:18px; }} .foto {{ width:42px; height:42px; }} }}
</style>
</head>
<body>
<div class="layout">
<aside class="sidebar">
<div class="brand"><span class="brand-mark">CF</span><span>CareerFlow AI</span></div>
<nav class="nav">{nav}</nav>
<div class="sidebar-foot">Painel local<br>Somente neste computador</div>
</aside>
<div class="content">
<header class="topbar">
<div class="perfil-topo">
<img class="foto" src="/foto" alt="Foto de {_e(perfil.nome)}">
<div><h1>{_e(titulo)}</h1><small>{_e(perfil.nome)} · Visão operacional · atualização automática a cada 60s</small></div>
</div>
<span class="pill {classe}">{_e(modo)}</span>
</header>
<main>
<div class="banner">
<div><div class="rotulo">Remetente</div><div class="valor">{_e(perfil.email)}</div></div>
<div><div class="rotulo">Ambiente</div><div class="valor">{_e(modo)}</div></div>
<div><div class="rotulo">Configuração</div><div class="valor">.env: {_e(env_presente)}</div></div>
<div><div class="rotulo">Projeto</div><div class="valor">{_e(settings.base_dir)}</div></div>
</div>
{conteudo}
</main>
</div>
</div>
<script>
setTimeout(() => location.reload(), 60000);
const campoFiltro = document.getElementById('filtro');
if (campoFiltro) {{
  campoFiltro.addEventListener('input', () => {{
    const termo = campoFiltro.value.toLowerCase();
    document.querySelectorAll('#tabela-vagas tbody tr').forEach(linha => {{
      linha.style.display = linha.textContent.toLowerCase().includes(termo) ? '' : 'none';
    }});
  }});
}}
</script>
</body>
</html>"""


def painel_html(settings: Settings) -> str:
    with Store(settings.db_path) as store:
        vagas = store.listar_vagas()
        candidaturas = store.listar_candidaturas()
        contadores = store.contendores()
        eventos = store.listar_eventos(limite=1000)

    perfil = _carregar_perfil(settings)
    matcher = Matcher(settings.score_minimo)
    notas = {vaga.id: matcher.avaliar(perfil, vaga).score for vaga in vagas}
    por_vaga = {candidatura.job_id: candidatura for candidatura in candidaturas}
    empresas = {vaga.id: vaga.empresa for vaga in vagas}
    ultimo_evento: dict[str, dict[str, str]] = {}
    for evento in eventos:
        ultimo_evento.setdefault(evento["vaga_id"], evento)
    com_email = sum(1 for vaga in vagas if vaga.email.strip())
    todos_meu_email = bool(vagas) and all(
        vaga.email.strip().lower() == perfil.email.strip().lower() for vaga in vagas
    )
    aviso_teste = (
        '<span class="badge aprovada" style="margin-left:8px">'
        "E-mail de teste: todas as vagas apontam para você</span>"
        if todos_meu_email
        else ""
    )

    cards = "".join(
        f'<div class="card"><div class="label">{_e(rotulo)}</div>'
        f'<div class="numero">{_e(valor)}</div>'
        f'<div class="detalhe">{_e(detalhe)}</div></div>'
        for rotulo, valor, detalhe in (
            ("Vagas", len(vagas), "no banco local"),
            ("Com e-mail", com_email, "destinatários possíveis"),
            ("Aguardando", contadores.get("aguardando", 0), "revisão pendente"),
            ("Aprovadas", contadores.get("aprovada", 0), "prontas para envio"),
            ("Simuladas", contadores.get("simulada", 0), "prévia salva"),
            ("Enviadas", contadores.get("enviada", 0), "SMTP confirmado"),
            ("Manuais", contadores.get("enviada_manual", 0), "confirmadas no portal"),
            ("Erros", contadores.get("erro", 0), "requer atenção"),
            ("Atualizações", len(eventos), "eventos registrados"),
        )
    )

    classes_status = {
        "aguardando": "aguardando",
        "aprovada": "aprovada",
        "simulada": "simulada",
        "enviada": "enviada",
        "enviada_manual": "enviada_manual",
        "erro": "erro",
    }
    classes_site = {"aberto": "aberto", "fechado": "fechado", "confirmar": "confirmar"}
    linhas = []
    for vaga in sorted(vagas, key=lambda item: (-notas.get(item.id, 0), item.empresa)):
        nota = notas.get(vaga.id, 0)
        destino = (
            f'<a href="mailto:{_e(vaga.email)}">{_e(vaga.email)}</a>'
            if vaga.email.strip()
            else '<span class="sem">sem e-mail cadastrado</span>'
        )
        origem = (
            f'<a href="{_e(vaga.link)}" target="_blank" rel="noopener">abrir vaga</a>'
            if vaga.link
            else "—"
        )
        candidatura = por_vaga.get(vaga.id)
        mensagem = (
            f'<a href="/mensagem/{_e(candidatura.id)}">ver mensagem</a>'
            if candidatura
            else "—"
        )
        classe_status = (
            classes_status.get(candidatura.status, "sem-status")
            if candidatura
            else "sem-status"
        )
        rotulo_status = candidatura.status if candidatura else "sem candidatura"
        status = f'<span class="badge {classe_status}">{_e(rotulo_status)}</span>'
        status_site = vaga.status_site or "confirmar"
        classe_site = classes_site.get(status_site, "confirmar")
        canal = (
            f'<a href="{_e(vaga.canal)}" target="_blank" rel="noopener">candidatar-se</a>'
            if vaga.canal
            else '<span class="sem">sem canal ativo</span>'
        )
        email_real = (
            f'<div class="sub"><a href="mailto:{_e(vaga.email_real)}">{_e(vaga.email_real)}</a></div>'
            if vaga.email_real
            else ""
        )
        verificado = (
            f'<span class="badge {classe_site}">{_e(status_site)}</span>'
            f'<div class="sub">{canal}</div>{email_real}'
        )
        evento = ultimo_evento.get(vaga.id)
        andamento = (
            f'<span class="badge aprovada">{_e(evento["tipo"])}</span>'
            f'<div class="sub">{_e(evento["criada_em"])}</div>'
            f'<div class="sub"><a href="/vaga/{_e(vaga.id)}">ver andamento</a></div>'
            if evento
            else '<span class="sem">sem atualização</span>'
        )
        linhas.append(
            "<tr>"
            f'<td><div class="empresa">{_e(vaga.empresa)}</div>'
            f'<div class="sub">{_e(vaga.titulo)}</div></td>'
            f'<td>{_e(vaga.localidade or "-")}<div class="sub">{_e(vaga.modalidade or "-")}</div></td>'
            f'<td>{_e(vaga.prazo or "sem prazo")}<div class="sub">{_e(vaga.bolsa or "-")}</div></td>'
            f'<td><div class="score"><span>{_e(nota)}</span>'
            f'<div class="barra"><span style="width:{nota}%"></span></div></div></td>'
            f"<td>{destino}</td>"
            f"<td>{verificado}</td>"
            f"<td>{andamento}</td>"
            f"<td>{origem}<div class=\"sub\">{mensagem}</div></td>"
            f"<td>{status}</td>"
            "</tr>"
        )

    corpo = "".join(linhas) or (
        '<tr><td colspan="9">Nenhuma vaga no banco. Rode '
        "<code>python pythom.py buscar</code>.</td></tr>"
    )
    atividade_itens = []
    for evento in eventos[:12]:
        empresa = empresas.get(evento["vaga_id"], evento["vaga_id"])
        detalhe = evento["detalhe"] or "sem detalhes"
        atividade_itens.append(
            f'<div class="atividade-item"><div class="empresa">{_e(empresa)}</div>'
            f'<span class="badge aprovada">{_e(evento["tipo"])}</span>'
            f'<div class="hora">{_e(evento["criada_em"])}</div>'
            f'<div class="detalhe">{_e(detalhe)}</div>'
            f'<a href="/vaga/{_e(evento["vaga_id"])}">ver andamento</a></div>'
        )
    atividade = "".join(atividade_itens) or "<p>Nenhuma atualização registrada.</p>"
    tabela = f"""
<div class="cards">{cards}</div>
<section class="panel">
<div class="panel-head">
<div><h2>Para onde as mensagens iriam {aviso_teste}</h2>
<p>Destinatário de teste vem de <code>data/vagas.json</code>. A coluna <strong>Canal verificado</strong> mostra o site real e e-mail público quando existe.</p></div>
<input id="filtro" class="filtro" type="search" placeholder="Filtrar empresa, vaga ou e-mail...">
</div>
<div class="table-wrap"><table id="tabela-vagas">
<thead><tr><th>Vaga</th><th>Local</th><th>Prazo / bolsa</th><th>Aderência</th>
<th>Para onde envia</th><th>Canal verificado</th><th>Andamento</th>
<th>Origem / mensagem</th><th>Status</th></tr></thead>
<tbody>{corpo}</tbody></table></div>
</section>
<section class="panel">
<div class="panel-head"><div><h2>Atividade recente</h2>
<p>Cada atualização aparece aqui e no histórico da vaga.</p></div></div>
<div style="padding:18px 20px"><div class="atividade">{atividade}</div></div>
</section>
<section class="panel">
<div class="panel-head"><div><h2>Fluxo de verificação</h2>
<p>Revisar, aprovar e simular o envio sem sair do terminal.</p></div>
<div class="acoes"><a class="btn" href="/pdf">Abrir currículo</a>
<a class="btn secundario" href="/emails">Ver prévias</a></div></div>
<div style="padding:18px 20px"><pre>python pythom.py revisar
python pythom.py aprovar --id ID_DA_CANDIDATURA
python pythom.py enviar
python pythom.py email-teste
python pythom.py candidatar --limite 5</pre></div>
</section>
"""
    return pagina_html(settings, "CareerFlow AI — painel", tabela, secao="painel")


def mensagem_html(settings: Settings, candidatura_id: str) -> str:
    with Store(settings.db_path) as store:
        candidatura = next(
            (item for item in store.listar_candidaturas() if item.id == candidatura_id), None
        )
        vaga = next(
            (item for item in store.listar_vagas() if item.id == candidatura.job_id),
            None,
        ) if candidatura else None

    if candidatura is None:
        vazio = '<section class="panel"><div class="panel-head"><h2>Candidatura não encontrada</h2></div></section>'
        return pagina_html(settings, "Mensagem não encontrada", vazio, secao="painel")

    destino = vaga.email if vaga and vaga.email else "sem e-mail cadastrado"
    origem = (
        f'<a href="{_e(vaga.link)}" target="_blank" rel="noopener">{_e(vaga.link)}</a>'
        if vaga and vaga.link
        else "—"
    )
    classes_status = {
        "aguardando": "aguardando",
        "aprovada": "aprovada",
        "simulada": "simulada",
        "enviada": "enviada",
        "enviada_manual": "enviada_manual",
        "erro": "erro",
    }
    classe_status = classes_status.get(candidatura.status, "sem-status")
    conteudo = f"""
<section class="panel">
<div class="panel-head"><div><h2>Mensagem individual</h2>
<p>ID: {_e(candidatura.id)}</p></div>
<div class="acoes"><a class="btn secundario" href="/">Voltar ao painel</a></div></div>
<div style="padding:18px 20px"><div class="banner" style="margin-bottom:0">
<div><div class="rotulo">Para</div><div class="valor">{_e(destino)}</div></div>
<div><div class="rotulo">Status</div><div class="valor"><span class="badge {classe_status}">{_e(candidatura.status)}</span></div></div>
<div><div class="rotulo">Origem da vaga</div><div class="valor">{origem}</div></div>
</div></div></section>
<section class="panel">
<div class="panel-head"><div><h2>Assunto</h2><p>{_e(candidatura.subject)}</p></div></div>
<div style="padding:18px 20px"><pre>{_e(candidatura.body)}</pre></div>
</section>
"""
    return pagina_html(settings, "CareerFlow AI — mensagem", conteudo, secao="painel")


def emails_html(settings: Settings) -> str:
    outbox = settings.outbox_path
    arquivos = sorted(outbox.glob("*.eml")) if outbox.exists() else []
    itens = "".join(
        f'<li><a href="/outbox/{_e(arquivo.name)}">{_e(arquivo.name)}</a> '
        f"({arquivo.stat().st_size} bytes)</li>"
        for arquivo in arquivos
    )
    lista = (
        f'<ul style="padding-left:20px; line-height:2">{itens}</ul>'
        if itens
        else "<p>Nenhuma prévia ainda. Aprove uma candidatura e rode "
        "<code>python pythom.py enviar</code>.</p>"
    )
    conteudo = f"""
<section class="panel">
<div class="panel-head"><div><h2>Prévias de e-mail</h2>
<p>Pasta: <code>{_e(outbox)}</code></p></div>
<div class="acoes"><a class="btn" href="/">Voltar ao painel</a></div></div>
<div style="padding:18px 20px">{lista}</div>
</section>
"""
    return pagina_html(settings, "CareerFlow AI — e-mails", conteudo, secao="emails")


def vaga_html(settings: Settings, vaga_id: str) -> str:
    with Store(settings.db_path) as store:
        vaga = next((item for item in store.listar_vagas() if item.id == vaga_id), None)
        candidatura = next(
            (item for item in store.listar_candidaturas() if item.job_id == vaga_id), None
        )
        eventos = store.listar_eventos(vaga_id, limite=200)

    if vaga is None:
        vazio = '<section class="panel"><div class="panel-head"><h2>Vaga não encontrada</h2></div></section>'
        return pagina_html(settings, "Vaga não encontrada", vazio, secao="painel")

    itens = "".join(
        '<li><div class="hora">' + _e(evento["criada_em"]) + "</div>"
        '<div><span class="badge aprovada">' + _e(evento["tipo"]) + "</span></div>"
        '<div class="detalhe">' + _e(evento["detalhe"] or "sem detalhes") + "</div></li>"
        for evento in eventos
    ) or '<li><div class="detalhe">Nenhuma atualização registrada.</div></li>'

    canal = (
        f'<a href="{_e(vaga.canal)}" target="_blank" rel="noopener">candidatar-se</a>'
        if vaga.canal
        else '<span class="sem">sem canal ativo</span>'
    )
    mensagem = (
        f'<a href="/mensagem/{_e(candidatura.id)}">ver mensagem gerada</a>'
        if candidatura
        else "—"
    )
    conteudo = f"""
<section class="panel">
<div class="panel-head"><div><h2>{_e(vaga.empresa)}</h2>
<p>{_e(vaga.titulo)}</p></div>
<div class="acoes"><a class="btn secundario" href="/">Voltar ao painel</a></div></div>
<div style="padding:18px 20px"><div class="banner" style="margin-bottom:0">
<div><div class="rotulo">Situação do site</div><div class="valor"><span class="badge {_e(vaga.status_site or 'confirmar')}">{_e(vaga.status_site or 'confirmar')}</span></div></div>
<div><div class="rotulo">Prazo</div><div class="valor">{_e(vaga.prazo or 'sem prazo')}</div></div>
<div><div class="rotulo">Destino de teste</div><div class="valor">{_e(vaga.email or 'sem e-mail')}</div></div>
<div><div class="rotulo">Candidatura</div><div class="valor">{_e(candidatura.status if candidatura else 'sem candidatura')}<br>{mensagem}</div></div>
</div></div></section>
<section class="panel">
<div class="panel-head"><div><h2>Canal verificado</h2><p>{canal}</p></div>
<div class="atualizacao">Atualização automática a cada 60s</div></div>
<div style="padding:18px 20px"><ul class="timeline">{itens}</ul></div>
</section>
"""
    return pagina_html(settings, f"CareerFlow AI — {vaga.empresa}", conteudo, secao="painel")


def criar_servidor(settings: Settings, host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def _html(self, conteudo: str, status: int = 200) -> None:
            dados = conteudo.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _arquivo(self, caminho: Path, tipo: str, nome: str | None = None) -> None:
            if not caminho.is_file():
                self.send_error(404)
                return
            dados = caminho.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.send_header(
                "Content-Disposition",
                f'inline; filename="{nome or caminho.name}"',
            )
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self) -> None:
            caminho = unquote(urlparse(self.path).path)
            if caminho in ("/", ""):
                self._html(painel_html(settings))
            elif caminho == "/health":
                self._html("ok")
            elif caminho == "/pdf":
                self._arquivo(settings.base_dir / "data" / "curriculo.pdf", "application/pdf")
            elif caminho == "/foto":
                self._arquivo(settings.foto_path, "image/jpeg")
            elif caminho == "/curriculo":
                arquivo_html = settings.base_dir / "data" / "curriculo.html"
                if not arquivo_html.is_file():
                    from .pdf import renderizar_html

                    origem = settings.base_dir / "data" / "curriculo.md"
                    dados = renderizar_html(origem.read_text(encoding="utf-8"))
                    self._html(dados)
                    return
                self._arquivo(arquivo_html, "text/html; charset=utf-8")
            elif caminho == "/emails":
                self._html(emails_html(settings))
            elif caminho.startswith("/outbox/"):
                nome = caminho.removeprefix("/outbox/")
                if nome != Path(nome).name:
                    self.send_error(400)
                    return
                self._arquivo(settings.outbox_path / nome, "text/plain; charset=utf-8", nome)
            elif caminho.startswith("/mensagem/"):
                self._html(mensagem_html(settings, caminho.removeprefix("/mensagem/")))
            elif caminho.startswith("/vaga/"):
                self._html(vaga_html(settings, caminho.removeprefix("/vaga/")))
            else:
                self.send_error(404)

    return ThreadingHTTPServer((host, port), Handler)


def servir(settings: Settings, host: str = "127.0.0.1", port: int = 8000, abrir: bool = False) -> None:
    servidor = criar_servidor(settings, host, port)
    url = f"http://{host}:{port}/"
    print(f"Painel: {url}")
    print("Pressione Ctrl+C para encerrar.")
    if abrir:
        import webbrowser

        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrado.")
    finally:
        servidor.server_close()
