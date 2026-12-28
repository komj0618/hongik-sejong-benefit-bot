"""CSV를 임베딩해 campus_benefits 테이블에 넣는다.

실행: python scripts/ingest_csv.py
여러 번 실행해도 중복되지 않고, 임베딩할 글이 바뀐 공지만 다시 임베딩한다.
"""

import csv
import sys
from datetime import date
from pathlib import Path

# app 폴더를 import할 수 있게 프로젝트 폴더를 경로에 추가한다.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.config import BASE_DIR
from app.db import connect, init_db
from app.rag import embed, make_embedding_text, split_content

CSV_PATH = BASE_DIR / "data" / "hongik_sejong_benefits_integrated_2025_2026.csv"

# ON CONFLICT: 같은 id가 이미 있으면 새로 넣지 않고 내용을 고친다.
UPSERT_SQL = """
INSERT INTO campus_benefits (
    id, category, title, deadline_text, deadline_date,
    content, source_url, updated_at, embedding_text, embedding
) VALUES (
    %(id)s, %(category)s, %(title)s, %(deadline)s, %(deadline_date)s,
    %(content)s, %(source_url)s, %(updated_at)s, %(embedding_text)s, %(embedding)s
)
ON CONFLICT (id) DO UPDATE SET
    category = EXCLUDED.category,
    title = EXCLUDED.title,
    deadline_text = EXCLUDED.deadline_text,
    deadline_date = EXCLUDED.deadline_date,
    content = EXCLUDED.content,
    source_url = EXCLUDED.source_url,
    updated_at = EXCLUDED.updated_at,
    embedding_text = EXCLUDED.embedding_text,
    embedding = EXCLUDED.embedding
"""


def check_row(row):
    """빈 값이나 잘못된 형식이 있으면 오류를 내고, 마감일을 날짜로 바꾼다."""
    for column, value in row.items():
        if not value:
            raise ValueError(f"{column} 값이 비어 있습니다.")
    if not row["source_url"].startswith("http"):
        raise ValueError("source_url이 링크가 아닙니다.")
    split_content(row["content"])  # 형식이 다르면 오류가 난다.

    if row["deadline"] in ("상시", "원문 확인 필요"):
        row["deadline_date"] = None
    else:
        row["deadline_date"] = date.fromisoformat(row["deadline"])


def load_rows():
    """CSV를 읽고 검사한다. 잘못된 행이 있으면 DB에 넣기 전에 멈춘다."""
    # Windows의 줄바꿈(\r\n)은 파일을 읽을 때 자동으로 \n으로 바뀐다.
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    ids = set()
    for row in rows:
        try:
            check_row(row)
        except ValueError as e:
            raise ValueError(f"{row['id']}: {e}")
        if row["id"] in ids:
            raise ValueError(f"{row['id']}: id가 중복됩니다.")
        ids.add(row["id"])
        row["embedding_text"] = make_embedding_text(row)
    return rows


def add_embeddings(rows):
    """행마다 벡터를 채운다. 글이 그대로면 DB에 있는 벡터를 다시 쓴다."""
    with connect() as conn:
        saved = conn.execute(
            "SELECT id, embedding_text, embedding FROM campus_benefits"
        ).fetchall()
    saved_rows = {row["id"]: row for row in saved}

    changed = []
    for row in rows:
        old = saved_rows.get(row["id"])
        if old and old["embedding_text"] == row["embedding_text"]:
            row["embedding"] = old["embedding"]
        else:
            changed.append(row)

    if changed:
        vectors = embed([row["embedding_text"] for row in changed])
        for row, vector in zip(changed, vectors):
            row["embedding"] = vector
    return len(changed)


def main():
    rows = load_rows()
    init_db()
    changed_count = add_embeddings(rows)

    with connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(UPSERT_SQL, rows)
        total = conn.execute("SELECT count(*) AS n FROM campus_benefits").fetchone()["n"]

    print(f"CSV {len(rows)}건 적재, 새로 임베딩 {changed_count}건, DB 전체 {total}건")
    if total > len(rows):
        print(f"주의: CSV에 없는 공지 {total - len(rows)}건이 DB에 남아 있습니다.")


if __name__ == "__main__":
    main()
