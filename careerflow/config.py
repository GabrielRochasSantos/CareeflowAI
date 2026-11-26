from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _load_env(path: Path) -> None:
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _flag(name: str, default: bool) -> bool:
    return os.getenv(name, "true" if default else "false").lower() not in {"0", "false", "no", "off"}


@dataclass(frozen=True)
class Settings:
    base_dir: Path
    dry_run: bool = True
    max_per_run: int = 10
    score_minimo: int = 35
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = ""
    serpapi_key: str = ""
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"
    pause_entre_envios: float = 2.0

    @classmethod
    def load(cls, base_dir: Path | None = None) -> "Settings":
        base = base_dir or Path(__file__).resolve().parent.parent
        _load_env(base / ".env")
        return cls(
            base_dir=base,
            dry_run=_flag("CAREERFLOW_DRY_RUN", True),
            max_per_run=int(os.getenv("CAREERFLOW_MAX_PER_RUN", "10")),
            score_minimo=int(os.getenv("CAREERFLOW_SCORE_MINIMO", "35")),
            smtp_host=os.getenv("CAREERFLOW_SMTP_HOST", ""),
            smtp_port=int(os.getenv("CAREERFLOW_SMTP_PORT", "587")),
            smtp_user=os.getenv("CAREERFLOW_SMTP_USER", ""),
            smtp_password=os.getenv("CAREERFLOW_SMTP_PASSWORD", ""),
            mail_from=os.getenv("CAREERFLOW_MAIL_FROM", ""),
            serpapi_key=os.getenv("CAREERFLOW_SERPAPI_KEY", ""),
            llm_api_key=os.getenv("CAREERFLOW_LLM_API_KEY", ""),
            llm_base_url=os.getenv("CAREERFLOW_LLM_BASE_URL", "https://api.openai.com/v1"),
            llm_model=os.getenv("CAREERFLOW_LLM_MODEL", "gpt-4o-mini"),
            pause_entre_envios=float(os.getenv("CAREERFLOW_PAUSE_ENTRE_ENVOS", "2.0")),
        )

    @property
    def perfil_path(self) -> Path:
        return self.base_dir / "data" / "perfil.json"

    @property
    def vagas_path(self) -> Path:
        return self.base_dir / "data" / "vagas.json"

    @property
    def db_path(self) -> Path:
        return self.base_dir / "data" / "careerflow.db"

    @property
    def outbox_path(self) -> Path:
        return self.base_dir / "data" / "outbox"

    @property
    def foto_path(self) -> Path:
        return self.base_dir / "data" / "foto-perfil.jpeg"
