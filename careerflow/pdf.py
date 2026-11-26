from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

NAVEGADORES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]


def localizar_navegador() -> str:
    for caminho in NAVEGADORES:
        if Path(caminho).exists():
            return caminho
    for nome in ("msedge", "chrome", "chromium"):
        encontrado = shutil.which(nome)
        if encontrado:
            return encontrado
    raise RuntimeError("Nenhum navegador com suporte a impressão em PDF foi encontrado.")


def renderizar_html(markdown: str) -> str:
    linhas = [linha.rstrip() for linha in markdown.splitlines()]
    blocos: list[tuple[str, str]] = []

    for indice, linha in enumerate(linhas):
        texto = linha.strip()
        if not texto:
            continue
        seguro = html.escape(texto)
        if indice == 0:
            blocos.append(("h1", seguro))
        elif indice == 1:
            blocos.append(("tagline", seguro))
        elif indice == 2:
            blocos.append(("contato", seguro))
        elif texto.startswith("•"):
            blocos.append(("li", html.escape(texto[1:].strip())))
        elif texto.isupper() and len(texto) <= 60:
            blocos.append(("h2", seguro))
        elif blocos and blocos[-1][0] == "li" and not texto.startswith("Gabriel Rocha Santos"):
            tipo, atual = blocos[-1]
            blocos[-1] = (tipo, atual + " " + seguro)
        else:
            blocos.append(("p", seguro))

    partes: list[str] = []
    lista_aberta = False
    for tipo, texto in blocos:
        if tipo == "li":
            if not lista_aberta:
                partes.append("<ul>")
                lista_aberta = True
            partes.append(f"<li>{texto}</li>")
            continue
        if lista_aberta:
            partes.append("</ul>")
            lista_aberta = False
        if tipo == "h1":
            partes.append(f"<h1>{texto}</h1>")
        elif tipo == "h2":
            partes.append(f"<h2>{texto}</h2>")
        elif tipo == "tagline":
            partes.append(f'<p class="tagline">{texto}</p>')
        elif tipo == "contato":
            partes.append(f'<p class="contato">{texto}</p>')
        else:
            partes.append(f"<p>{texto}</p>")
    if lista_aberta:
        partes.append("</ul>")

    corpo = "\n".join(partes)
    return f"""<!doctype html>
<html lang="pt-br">
<head>
<meta charset="utf-8">
<title>Currículo - Gabriel Rocha Santos</title>
<style>
@page {{ size: A4; margin: 14mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 10.5pt; line-height: 1.35; color: #1c2530; margin: 0; }}
h1 {{ font-size: 20pt; letter-spacing: 1px; margin: 0 0 2mm; color: #12305a; }}
h2 {{ font-size: 11pt; text-transform: uppercase; letter-spacing: .6px; margin: 5mm 0 2mm; padding-bottom: 1mm; border-bottom: 1.5px solid #2e6fb7; color: #12305a; }}
p {{ margin: 0 0 1.5mm; }}
.tagline {{ font-size: 10pt; color: #2e6fb7; font-weight: bold; margin-bottom: 1mm; }}
.contato {{ font-size: 9.5pt; color: #44515f; margin-bottom: 3mm; }}
ul {{ margin: 0 0 2mm; padding-left: 5mm; }}
li {{ margin-bottom: 1mm; }}
</style>
</head>
<body>
{corpo}
</body>
</html>
"""


def gerar_pdf(origem: Path, destino: Path) -> Path:
    if not origem.exists():
        raise SystemExit(f"Currículo não encontrado: {origem}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    html_path = origem.with_suffix(".html")
    html_path.write_text(renderizar_html(origem.read_text(encoding="utf-8")), encoding="utf-8")

    navegador = localizar_navegador()
    with tempfile.TemporaryDirectory(prefix="careerflow-browser-") as temp_dir:
        comando = [
            navegador,
            "--headless",
            "--disable-gpu",
            "--no-first-run",
            "--no-pdf-header-footer",
            f"--user-data-dir={temp_dir}",
            "--virtual-time-budget=3000",
            f"--print-to-pdf={destino}",
            html_path.as_uri(),
        ]
        resultado = subprocess.run(comando, capture_output=True, text=True, timeout=90)

    for _ in range(75):
        if destino.exists() and destino.stat().st_size > 0:
            return destino
        time.sleep(0.2)

    detalhe = resultado.stderr.strip() or resultado.stdout.strip()
    raise RuntimeError(f"Falha ao gerar PDF: {detalhe}")
