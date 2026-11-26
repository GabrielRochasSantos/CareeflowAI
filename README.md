# CareerFlow AI

Sistema local para encontrar vagas de estágio em São Paulo, avaliar aderência ao perfil de Gabriel Rocha Santos, gerar mensagens personalizadas e enviar currículo apenas após aprovação.

## Fluxo

`perfil.json` + `vagas.json` → busca → matching → mensagem → revisão → aprovação → envio → registro.

O envio real começa desligado (`CAREERFLOW_DRY_RUN=true`). Nesse modo, as mensagens são salvas como prévia em `data/outbox/` e nada sai por e-mail.

## Estrutura

- `pythom.py`: ponto de entrada da CLI.
- `careerflow/models.py`: perfil, vaga, resultado do matching e candidatura.
- `careerflow/matcher.py`: pontuação de aderência (skills, área, modalidade, local, prazo).
- `careerflow/generator.py`: mensagem por template ou por API de IA configurada.
- `careerflow/sender.py`: montagem do e-mail, anexo do currículo e envio SMTP.
- `careerflow/store.py`: banco SQLite com vagas e status das candidaturas.
- `careerflow/cli.py`: comandos de busca, revisão, aprovação, envio, status e painel.
- `careerflow/web.py`: painel local em `http://127.0.0.1:8000` para ver vagas, mensagens, anexo e prévias.
- `data/curriculo.md`: currículo definitivo em texto, fonte do perfil.
- `data/curriculo.pdf`: versão gerada para anexo nos e-mails.
- `data/foto-perfil.jpeg`: foto exibida no topo do painel; substitua este arquivo para trocar a imagem.
- `data/perfil.json`: dados estruturados extraídos do currículo.
- `data/vagas.json`: vagas pesquisadas, com prazo, links e e-mail quando disponível.
- `.env.example`: modelo de configuração.

## Como rodar

No diretório do projeto:

```
python pythom.py init
python pythom.py buscar --limit 10
python pythom.py revisar
python pythom.py aprovar --id ID_DA_CANDIDATURA
python pythom.py enviar
python pythom.py status
python pythom.py pdf
python pythom.py web --abrir
```

O comando `pdf` converte `data/curriculo.md` em `data/curriculo.pdf` usando o navegador instalado.

O comando `web` sobe um painel local e, com `--abrir`, abre no navegador padrão. Ele mostra o modo de envio, o remetente, as vagas, a nota de aderência, a coluna **Para onde envia**, o **Canal verificado** e o texto da mensagem. Use `Ctrl+C` no terminal para encerrar.

O comando `candidatar` abre os portais verificados no Chromium gerenciado pelo Playwright, preenche nome/e-mail/telefone/cidade e anexa o `curriculo.pdf` quando encontra campo de arquivo. Ele **não clica em Enviar**: você revisa cada página e confirma manualmente. Pressione `Enter` no terminal para abrir a próxima.

Para buscar e gerar em um único passo: `python pythom.py run`. Para enviar no mesmo comando, use `python pythom.py run --send` (ainda exige aprovação prévia).

### Testar e-mail

O `.env` já está criado com Gmail e `sgabrielrocha86@gmail.com`, mas `CAREERFLOW_SMTP_PASSWORD` está vazio.

1. Ative a verificação em duas etapas na conta Google.
2. Gere uma **senha de app** para `Mail`.
3. Cole os 16 caracteres em `CAREERFLOW_SMTP_PASSWORD=` no `.env`, sem aspas.
4. Rode:

```
python pythom.py email-teste
python pythom.py candidatar --limite 5
```

Sem senha, o comando salva `data\outbox\teste-email.eml`. Com senha, envia de verdade para o seu e-mail, mesmo com `CAREERFLOW_DRY_RUN=true`; as candidaturas continuam em simulação. Nunca compartilhe a senha de app.

Todas as vagas em `data/vagas.json` estão com seu e-mail como destinatário de teste, então a coluna **“Para onde envia”** não mostra mais “sem e-mail cadastrado”. A coluna **“Canal verificado”** mostra o site real de candidatura e o e-mail público quando existe.

## Verificação dos sites

Em 20/11/2026, as 26 vagas foram revisadas: **21 abertas**, **3 fechadas** e **2 a confirmar**. Somente R1Ti (`rh@r1ti.com.br`) e Gentrop (`contato@gentrop.com`) têm e-mail público; as demais usam formulários/portais (Gupy, Workday, Cia de Talentos, Bettha etc.) e precisam de candidatura pelo link. Antes de envio real para empresas, substitua os e-mails de teste pelos contatos reais.

## Andamento por vaga

Cada vaga tem histórico no painel: **ver andamento** abre `/vaga/ID` com a linha do tempo de eventos (site verificado, candidatura aprovada, portal aberto, portal revisado, e-mail simulado/enviado/erro). A tabela mostra o último evento e há um painel de **Atividade recente**. O painel recarrega sozinho a cada 60s. Ao usar `candidatar`, o comando pergunta se você enviou; confirmando com `s`, a candidatura vira `enviada_manual` e o evento aparece no painel.

## Subir o sistema

O projeto inclui `render.yaml`. No Render, crie um **Web Service** a partir deste repositório; ele usa `python pythom.py web --host 0.0.0.0 --port $PORT`, instala o Playwright no build e expõe `/health`.

Antes de publicar, preencha no painel do Render as variáveis marcadas como `sync: false` (`CAREERFLOW_MAIL_FROM`, `CAREERFLOW_SMTP_USER`, `CAREERFLOW_SMTP_PASSWORD`). O banco é criado automaticamente na primeira inicialização se estiver vazio.

Localmente o painel continua em `127.0.0.1:8000`. Antes de candidaturas reais, configure o SMTP, troque os e-mails de teste e decida entre envio por e-mail e preenchimento dos portais verificados.

### Abrir o painel pelo terminal

```
cd "C:\Users\Fakyn\Downloads\CareerFlow AI"
python pythom.py web --abrir
```

Ele abre `http://127.0.0.1:8000/` no navegador padrão. O painel usa tema escuro, mostra a foto do topo, métricas, aderência, filtro, destino de cada e-mail, mensagens e prévias. Para outra porta: `python pythom.py web --port 8080 --abrir`. Se não abrir sozinho, copie a URL que aparece no terminal. No terminal do painel, `Ctrl+C` encerra o servidor.

## Configuração

Copie `.env.example` para `.env` e preencha conforme necessário:

- `CAREERFLOW_DRY_RUN`: mantenha `true` até revisar as mensagens.
- `CAREERFLOW_SMTP_*` e `CAREERFLOW_MAIL_FROM`: necessários para envio real.
- `CAREERFLOW_SERPAPI_KEY`: habilita busca ao vivo além da lista em `vagas.json`.
- `CAREERFLOW_LLM_API_KEY`: habilita redação por IA; sem chave, o sistema usa template.
- `CAREERFLOW_MAX_PER_RUN`: limite de envios por execução.

O envio real também exige o e-mail da vaga preenchido em `data/vagas.json`. Atualmente apenas a R1Ti possui e-mail cadastrado.

## Testes

```
python -m unittest discover -s tests -v
```

## Dados pendentes

- Previsão de formatura.
- Nível de inglês.
- Link do GitHub/portfólio, incluindo o projeto Waze Clone.
- E-mail de contato das demais vagas.

## Próximos passos

1. Coletar vagas automaticamente de Gupy e LinkedIn.
2. Filtrar por previsão de formatura e exigência de inglês.
3. Registrar respostas e acompanhar status das candidaturas.
