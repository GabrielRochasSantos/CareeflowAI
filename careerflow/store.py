from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .models import Application, Job


def agora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self._criar_tabelas()

    def _criar_tabelas(self) -> None:
        with self.connection:
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS vagas (
                    id TEXT PRIMARY KEY,
                    dados TEXT NOT NULL,
                    primeira_visualizacao TEXT NOT NULL
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS candidaturas (
                    id TEXT PRIMARY KEY,
                    vaga_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    assunto TEXT NOT NULL,
                    corpo TEXT NOT NULL,
                    criada_em TEXT NOT NULL,
                    enviada_em TEXT,
                    erro TEXT NOT NULL DEFAULT ''
                )
                """
            )
            self.connection.execute(
                """
                CREATE TABLE IF NOT EXISTS eventos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vaga_id TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    detalhe TEXT NOT NULL DEFAULT '',
                    criada_em TEXT NOT NULL
                )
                """
            )

    def salvar_vagas(self, vagas: list[Job]) -> int:
        total = 0
        with self.connection:
            for vaga in vagas:
                if not vaga.id:
                    continue
                cursor = self.connection.execute(
                    "INSERT INTO vagas (id, dados, primeira_visualizacao) VALUES (?, ?, ?) "
                    "ON CONFLICT(id) DO UPDATE SET dados = excluded.dados",
                    (vaga.id, json.dumps(vaga.to_dict(), ensure_ascii=False), agora()),
                )
                total += cursor.rowcount
        return total

    def listar_vagas(self) -> list[Job]:
        linhas = self.connection.execute("SELECT dados FROM vagas").fetchall()
        return [Job.from_dict(json.loads(linha["dados"])) for linha in linhas]

    def candidatura_existe(self, vaga_id: str) -> bool:
        linha = self.connection.execute(
            "SELECT 1 FROM candidaturas WHERE vaga_id = ? LIMIT 1", (vaga_id,)
        ).fetchone()
        return linha is not None

    def enfileirar(self, vaga_id: str, assunto: str, corpo: str) -> Application:
        candidatura = Application(
            id=f"{vaga_id}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}",
            job_id=vaga_id,
            status="aguardando",
            subject=assunto,
            body=corpo,
            created_at=agora(),
        )
        with self.connection:
            self.connection.execute(
                """
                INSERT INTO candidaturas (id, vaga_id, status, assunto, corpo, criada_em)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    candidatura.id,
                    candidatura.job_id,
                    candidatura.status,
                    candidatura.subject,
                    candidatura.body,
                    candidatura.created_at,
                ),
            )
        return candidatura

    def listar_candidaturas(self, status: str | None = None) -> list[Application]:
        if status:
            linhas = self.connection.execute(
                "SELECT * FROM candidaturas WHERE status = ? ORDER BY criada_em", (status,)
            ).fetchall()
        else:
            linhas = self.connection.execute(
                "SELECT * FROM candidaturas ORDER BY criada_em"
            ).fetchall()
        return [
            Application(
                id=linha["id"],
                job_id=linha["vaga_id"],
                status=linha["status"],
                subject=linha["assunto"],
                body=linha["corpo"],
                created_at=linha["criada_em"],
                sent_at=linha["enviada_em"],
                error=linha["erro"],
            )
            for linha in linhas
        ]

    def atualizar_status(self, candidatura_id: str, status: str, erro: str = "") -> None:
        enviada_em = agora() if status in {"enviada", "simulada"} else None
        with self.connection:
            self.connection.execute(
                "UPDATE candidaturas SET status = ?, enviada_em = ?, erro = ? WHERE id = ?",
                (status, enviada_em, erro, candidatura_id),
            )

    def contendores(self) -> dict[str, int]:
        linhas = self.connection.execute(
            "SELECT status, COUNT(*) AS total FROM candidaturas GROUP BY status"
        ).fetchall()
        return {linha["status"]: linha["total"] for linha in linhas}

    def registrar_evento(self, vaga_id: str, tipo: str, detalhe: str = "") -> None:
        with self.connection:
            self.connection.execute(
                "INSERT INTO eventos (vaga_id, tipo, detalhe, criada_em) VALUES (?, ?, ?, ?)",
                (vaga_id, tipo, detalhe, agora()),
            )

    def listar_eventos(self, vaga_id: str | None = None, limite: int = 100) -> list[dict[str, str]]:
        if vaga_id:
            linhas = self.connection.execute(
                "SELECT * FROM eventos WHERE vaga_id = ? ORDER BY criada_em DESC, id DESC LIMIT ?",
                (vaga_id, limite),
            ).fetchall()
        else:
            linhas = self.connection.execute(
                "SELECT * FROM eventos ORDER BY criada_em DESC, id DESC LIMIT ?", (limite,)
            ).fetchall()
        return [
            {
                "vaga_id": linha["vaga_id"],
                "tipo": linha["tipo"],
                "detalhe": linha["detalhe"],
                "criada_em": linha["criada_em"],
            }
            for linha in linhas
        ]

    def evento_existe(self, vaga_id: str, tipo: str) -> bool:
        linha = self.connection.execute(
            "SELECT 1 FROM eventos WHERE vaga_id = ? AND tipo = ? LIMIT 1", (vaga_id, tipo)
        ).fetchone()
        return linha is not None

    def fechar(self) -> None:
        self.connection.close()

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.fechar()
