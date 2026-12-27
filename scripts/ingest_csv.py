"""CSV → 임베딩 → campus_benefits 적재 (id 기준 Upsert).

사용법: python scripts/ingest_csv.py [--csv 경로] [--force]
임베딩할 글(제목·분류·본문·관련어)이 바뀐 행만 다시 임베딩한다. 임베딩 모델을 바꿨다면 --force를 쓴다.
"""

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import BASE_DIR
from app.db import connect, init_db
from app.rag import ALWAYS, CHECK_REQUIRED, CONTENT_PATTERN, embed, embedding_text

DEFAULT_CSV = BASE_DIR / "data" / "hongik_sejong_benefits_integrated_2025_2026.csv"
COLUMNS = ["id", "category", "title", "deadline", "content", "source_url", "updated_at"]
NO_DATE_DEADLINES = {ALWAYS, CHECK_REQUIRED}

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


def load_rows(path: Path) -> list[dict]:
    """CSV를 읽고 검사한다. 문제가 하나라도 있으면 적재하지 않는다."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"컬럼이 다릅니다: {reader.fieldnames}")
        raw_rows = list(reader)

    rows, errors, seen = [], [], set()
    for line, raw in enumerate(raw_rows, start=1):
        if None in raw or any(not (raw[c] or "").strip() for c in COLUMNS):
            errors.append(f"{line}번째 행: 빈 값이 있거나 열 개수가 다릅니다.")
            continue
        row = {c: raw[c].strip() for c in COLUMNS}
        row["content"] = row["content"].replace("\r\n", "\n")
        if row["id"] in seen:
            errors.append(f"{row['id']}: id가 중복됩니다.")
        seen.add(row["id"])
        if not CONTENT_PATTERN.fullmatch(row["content"]):
            errors.append(f"{row['id']}: content 형식이 다릅니다.")
        if not row["source_url"].startswith(("http://", "https://")):
            errors.append(f"{row['id']}: source_url이 링크가 아닙니다.")
        try:
            row["updated_at"] = date.fromisoformat(row["updated_at"])
            row["deadline_date"] = (
                None
                if row["deadline"] in NO_DATE_DEADLINES
                else date.fromisoformat(row["deadline"])
            )
        except ValueError:
            errors.append(f"{row['id']}: 날짜 형식이 다릅니다.")
        rows.append(row)

    if not rows and not errors:
        errors.append("데이터가 없습니다.")
    if errors:
        raise ValueError("CSV 검사 실패\n- " + "\n- ".join(errors))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--force", action="store_true", help="모든 행을 다시 임베딩")
    args = parser.parse_args()

    try:
        rows = load_rows(args.csv)
    except ValueError as error:
        sys.exit(str(error))

    init_db()
    with connect() as conn:
        stored = {
            r["id"]: r
            for r in conn.execute(
                "SELECT id, embedding_text, embedding FROM campus_benefits"
            )
        }

    to_embed = []
    for row in rows:
        row["embedding_text"] = embedding_text(row)
        old = stored.get(row["id"])
        if old and not args.force and old["embedding_text"] == row["embedding_text"]:
            row["embedding"] = old["embedding"]
        else:
            to_embed.append(row)

    if to_embed:
        vectors = embed([row["embedding_text"] for row in to_embed])
        for row, vector in zip(to_embed, vectors):
            row["embedding"] = vector

    with connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(UPSERT_SQL, rows)
        total = conn.execute("SELECT count(*) AS n FROM campus_benefits").fetchone()["n"]

    print(f"CSV {len(rows)}건 적재, 새로 임베딩 {len(to_embed)}건, DB 전체 {total}건")
    missing = sorted(set(stored) - {r["id"] for r in rows})
    if missing:
        print(f"주의: CSV에 없는 {len(missing)}건이 DB에 남아 있습니다: {missing}")


if __name__ == "__main__":
    main()
