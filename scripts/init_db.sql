-- 여러 번 실행해도 안전하다. 기존 테이블과 데이터는 변경하지 않는다.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS campus_benefits (
    id             TEXT PRIMARY KEY,
    category       TEXT NOT NULL,
    title          TEXT NOT NULL,
    deadline_text  TEXT NOT NULL,          -- CSV 원문: 날짜 | 상시 | 원문 확인 필요
    deadline_date  DATE,                   -- 날짜인 경우만. D-Day 계산과 마감 필터용
    content        TEXT NOT NULL,
    source_url     TEXT NOT NULL,
    updated_at     DATE NOT NULL,
    embedding_text TEXT NOT NULL,          -- 실제로 임베딩한 글. 바뀐 행만 다시 임베딩하는 데 사용
    embedding      VECTOR(1536) NOT NULL   -- text-embedding-3-small
);

-- 약 100건 규모에서는 전체를 비교하는 정확 검색이 충분히 빨라 벡터 인덱스를 두지 않는다.
-- 데이터가 크게 늘면 다음을 추가한다.
-- CREATE INDEX ON campus_benefits USING hnsw (embedding vector_cosine_ops);

CREATE TABLE IF NOT EXISTS chat_logs (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    session_id   TEXT NOT NULL,
    response_id  TEXT,
    question     TEXT NOT NULL,
    answer       TEXT,
    called_tools TEXT[] NOT NULL DEFAULT '{}',
    response_ms  INTEGER,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);
