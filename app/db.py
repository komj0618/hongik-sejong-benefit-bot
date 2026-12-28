"""PostgreSQL(pgvector) 연결."""

import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row

from app.config import BASE_DIR, DB_CONFIG


def init_db():
    """테이블을 만든다. 이미 있으면 그대로 둔다."""
    sql = (BASE_DIR / "scripts" / "init_db.sql").read_text(encoding="utf-8")
    with psycopg.connect(**DB_CONFIG, connect_timeout=5) as conn:
        conn.execute(sql)


def connect():
    """DB에 연결한다. with 블록이 끝나면 자동으로 저장(commit)하고 닫는다."""
    # dict_row: 조회 결과를 row["title"]처럼 컬럼 이름으로 꺼낼 수 있게 한다.
    conn = psycopg.connect(**DB_CONFIG, connect_timeout=5, row_factory=dict_row)
    register_vector(conn)
    return conn
