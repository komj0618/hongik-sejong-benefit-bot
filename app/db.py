"""PostgreSQL(pgvector) 연결."""

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from app.config import BASE_DIR, settings

INIT_SQL_PATH = BASE_DIR / "scripts" / "init_db.sql"


def connect(*, vector: bool = True) -> psycopg.Connection:
    """`with connect() as conn:`으로 사용한다. 정상 종료 시 커밋, 예외 시 롤백된다."""
    conn = psycopg.connect(
        host=settings.db_host,
        port=settings.db_port,
        dbname=settings.db_name,
        user=settings.db_user,
        password=settings.db_password,
        connect_timeout=5,
        row_factory=dict_row,
    )
    if vector:
        try:
            register_vector(conn)
        except Exception:
            conn.close()
            raise
    return conn


def init_db() -> None:
    """테이블을 만든다. 이미 있으면 그대로 둔다."""
    # vector 확장이 아직 없을 수 있으므로 타입 등록 없이 연결한다.
    with connect(vector=False) as conn:
        conn.execute(INIT_SQL_PATH.read_text(encoding="utf-8"))
