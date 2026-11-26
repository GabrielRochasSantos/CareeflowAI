from __future__ import annotations

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from careerflow.automacao import preencher_formulario
from careerflow.config import Settings
from careerflow.generator import renderizar_template
from careerflow.matcher import Matcher, dias_ate, parse_data
from careerflow.notificacao import enviar_teste
from careerflow.models import Application, Job, MatchResult, Profile, Projeto
from careerflow.pdf import renderizar_html
from careerflow.search import SeedSource
from careerflow.sender import enviar_candidatura
from careerflow.store import Store
from careerflow.web import painel_html


def perfil_exemplo() -> Profile:
    return Profile(
        nome="Gabriel Rocha Santos",
        email="gabriel@example.com",
        telefone="(11) 99999-9999",
        competencias=["Python", "SQL", "Java", "Git"],
        projetos=[Projeto(nome="Waze Clone", tecnologias=["Java", "Spring Boot"])],
        areas_interesse=["Tecnologia", "Dados"],
        modalidades=["Presencial", "Híbrido"],
        cidades=["São Paulo"],
    )


def vaga_exemplo() -> Job:
    return Job(
        id="vaga-1",
        empresa="Empresa X",
        titulo="Estágio em Desenvolvimento",
        area="Tecnologia",
        localidade="São Paulo",
        modalidade="Híbrido",
        prazo=(date.today().replace(day=28).isoformat()),
        bolsa="R$ 1.500",
        requisitos=["Python", "SQL", "Git"],
        descricao="Desenvolvimento de APIs",
        publicada=date.today().isoformat(),
    )


class MatcherTest(unittest.TestCase):
    def test_parse_data(self) -> None:
        self.assertEqual(parse_data("2026-11-20"), date(2026, 11, 20))
        self.assertEqual(parse_data("20/11/2026"), date(2026, 11, 20))
        self.assertIsNone(parse_data("em breve"))

    def test_dias_ate(self) -> None:
        self.assertEqual(dias_ate("2026-11-22", date(2026, 11, 20)), 2)

    def test_matcher_aprova_vaga_alinhada(self) -> None:
        matcher = Matcher(score_minimo=50)
        resultado = matcher.avaliar(perfil_exemplo(), vaga_exemplo())
        self.assertGreaterEqual(resultado.score, 50)
        self.assertTrue(any("Skills" in item for item in resultado.motivos))

    def test_matcher_penaliza_prazo_encerrado(self) -> None:
        vaga = vaga_exemplo()
        vaga.prazo = "2020-01-01"
        matcher = Matcher(score_minimo=0)
        atual = matcher.avaliar(perfil_exemplo(), vaga).score
        vaga.prazo = None
        anterior = matcher.avaliar(perfil_exemplo(), vaga).score
        self.assertLess(atual, anterior)

    def test_matcher_penaliza_site_encerrado(self) -> None:
        vaga = vaga_exemplo()
        vaga.status_site = "fechado"
        matcher = Matcher(score_minimo=0)
        fechada = matcher.avaliar(perfil_exemplo(), vaga)
        vaga.status_site = "aberto"
        aberta = matcher.avaliar(perfil_exemplo(), vaga)
        self.assertLess(fechada.score, aberta.score)
        self.assertTrue(any("encerrada" in item for item in fechada.motivos))

    def test_selecionar_ordena_por_score(self) -> None:
        primeira = vaga_exemplo()
        segunda = vaga_exemplo()
        segunda.id = "vaga-2"
        segunda.requisitos = []
        segunda.bolsa = ""
        resultados = Matcher(score_minimo=0).selecionar(perfil_exemplo(), [segunda, primeira])
        self.assertEqual(resultados[0].job.id, primeira.id)


class SearchTest(unittest.TestCase):
    def test_seed_source_carrega_vagas(self) -> None:
        with tempfile.TemporaryDirectory() as diretorio:
            caminho = Path(diretorio) / "vagas.json"
            caminho.write_text(json.dumps([vaga_exemplo().to_dict()]), encoding="utf-8")
            vagas = SeedSource(caminho).search()
            self.assertEqual(len(vagas), 1)
            self.assertEqual(vagas[0].empresa, "Empresa X")


class GeneratorTest(unittest.TestCase):
    def test_template_informa_dados_do_perfil(self) -> None:
        perfil = perfil_exemplo()
        match = MatchResult(job=vaga_exemplo(), score=80, motivos=["Skills: Python"])
        assunto, corpo = renderizar_template(perfil, match)
        self.assertIn("Gabriel Rocha Santos", assunto)
        self.assertIn("Python", corpo)
        self.assertIn("Waze Clone", corpo)
        self.assertIn("Empresa X", corpo)


class PdfTest(unittest.TestCase):
    def test_html_do_curriculo(self) -> None:
        conteudo = "GABRIEL ROCHA SANTOS\nBackend | Java\nSão Paulo - SP\nPROJETOS\n• Waze Clone\n• Java e Spring Boot"
        html = renderizar_html(conteudo)
        self.assertIn("<h1>GABRIEL ROCHA SANTOS</h1>", html)
        self.assertIn("<li>Waze Clone</li>", html)
        self.assertIn("<h2>PROJETOS</h2>", html)


class StoreTest(unittest.TestCase):
    def test_fila_e_aprovacao(self) -> None:
        with tempfile.TemporaryDirectory() as diretorio:
            with Store(Path(diretorio) / "careerflow.db") as store:
                store.salvar_vagas([vaga_exemplo()])
                candidatura = store.enfileirar("vaga-1", "Assunto", "Corpo")
                self.assertEqual(store.contendores()["aguardando"], 1)
                store.atualizar_status(candidatura.id, "aprovada")
                self.assertEqual(store.contendores()["aprovada"], 1)
                self.assertTrue(store.candidatura_existe("vaga-1"))

    def test_eventos_por_vaga(self) -> None:
        with tempfile.TemporaryDirectory() as diretorio:
            with Store(Path(diretorio) / "careerflow.db") as store:
                store.salvar_vagas([vaga_exemplo()])
                store.registrar_evento("vaga-1", "site_verificado", "aberto")
                store.registrar_evento("vaga-1", "portal_aberto", "formulário preenchido")
                eventos = store.listar_eventos("vaga-1")
                self.assertEqual(len(eventos), 2)
                self.assertEqual(eventos[0]["tipo"], "portal_aberto")
                self.assertTrue(store.evento_existe("vaga-1", "site_verificado"))


class SenderTest(unittest.TestCase):
    def test_dry_run_salva_previa(self) -> None:
        with tempfile.TemporaryDirectory() as diretorio:
            base = Path(diretorio)
            settings = Settings(base_dir=base, dry_run=True)
            perfil = perfil_exemplo()
            candidatura = Application("app-1", "vaga-1", "aprovada", "Assunto", "Corpo", "2026-11-20T00:00:00+00:00")
            status, detalhe = enviar_candidatura(perfil, vaga_exemplo(), candidatura, settings)
            self.assertEqual(status, "simulada")
            self.assertTrue((base / "data" / "outbox" / "app-1.eml").exists())
            self.assertIn("Prévia", detalhe)


class AutomacaoTest(unittest.TestCase):
    def test_preenche_campos_e_anexa_curriculo(self) -> None:
        class Campo:
            def __init__(self) -> None:
                self.valor = ""

            @property
            def first(self) -> "Campo":
                return self

            def count(self) -> int:
                return 1

            def is_visible(self) -> bool:
                return True

            def fill(self, valor: str) -> None:
                self.valor = valor

            def set_input_files(self, caminho: str) -> None:
                self.valor = caminho

        class Pagina:
            def __init__(self) -> None:
                self.campos = {"arquivo": Campo(), "email": Campo(), "texto": Campo()}

            def locator(self, seletor: str) -> Campo:
                if "file" in seletor:
                    return self.campos["arquivo"]
                if "email" in seletor:
                    return self.campos["email"]
                return self.campos["texto"]

        with tempfile.TemporaryDirectory() as diretorio:
            curriculo = Path(diretorio) / "curriculo.pdf"
            curriculo.write_bytes(b"%PDF-1.4")
            pagina = Pagina()
            preenchidos = preencher_formulario(pagina, perfil_exemplo(), curriculo)
            self.assertIn("nome", preenchidos)
            self.assertIn("e-mail", preenchidos)
            self.assertIn("curriculo.pdf", preenchidos)
            self.assertEqual(pagina.campos["email"].valor, "gabriel@example.com")


class EmailTest(unittest.TestCase):
    def test_sem_smtp_salva_previa_para_o_perfil(self) -> None:
        with tempfile.TemporaryDirectory() as diretorio:
            base = Path(diretorio)
            perfil = perfil_exemplo()
            (base / "data").mkdir()
            (base / "data" / "careerflow.db").touch()
            settings = Settings(base_dir=base)
            status, detalhe = enviar_teste(settings, perfil)
            self.assertEqual(status, "previa")
            self.assertIn("teste-email.eml", detalhe)
            conteudo = (base / "data" / "outbox" / "teste-email.eml").read_text(encoding="utf-8")
            self.assertIn("gabriel@example.com", conteudo)
            self.assertIn("CareerFlow AI", conteudo)


class WebTest(unittest.TestCase):
    def test_painel_mostra_destino_e_status(self) -> None:
        with tempfile.TemporaryDirectory() as diretorio:
            base = Path(diretorio)
            (base / "data").mkdir()
            vaga = vaga_exemplo()
            vaga.email = "rh@example.com"
            vaga.link = "https://example.com/vaga"
            (base / "data" / "perfil.json").write_text(
                json.dumps(perfil_exemplo().to_dict()), encoding="utf-8"
            )
            with Store(base / "data" / "careerflow.db") as store:
                store.salvar_vagas([vaga])
                store.enfileirar("vaga-1", "Assunto", "Corpo")
            conteudo = painel_html(Settings(base_dir=base))
            self.assertIn("Empresa X", conteudo)
            self.assertIn("rh@example.com", conteudo)
            self.assertIn("aguardando", conteudo)
            self.assertIn("Para onde as mensagens iriam", conteudo)
            self.assertIn('src="/foto"', conteudo)
            self.assertIn("Andamento", conteudo)
            self.assertIn("Atividade recente", conteudo)


if __name__ == "__main__":
    unittest.main()
