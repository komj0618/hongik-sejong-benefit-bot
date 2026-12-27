""".env에서 설정을 읽는다."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _required(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"환경변수 {name}이(가) 없습니다. .env를 확인하세요.")
    return value


@dataclass(frozen=True)
class Settings:
    # repr=False: 로그나 오류 메시지에 비밀값이 찍히지 않게 한다.
    openai_api_key: str = field(repr=False)
    openai_model: str
    reasoning_effort: str
    embedding_model: str
    embedding_dim: int
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str = field(repr=False)


settings = Settings(
    openai_api_key=_required("OPENAI_API_KEY"),
    openai_model=_required("OPENAI_MODEL"),
    reasoning_effort=os.getenv("REASONING_EFFORT", "low"),
    embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
    embedding_dim=int(os.getenv("EMBEDDING_DIM", "1536")),
    db_host=os.getenv("DB_HOST", "localhost"),
    db_port=int(os.getenv("DB_PORT", "5432")),
    db_name=_required("DB_NAME"),
    db_user=_required("DB_USER"),
    db_password=_required("DB_PASSWORD"),
)
