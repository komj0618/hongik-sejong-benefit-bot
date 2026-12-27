"""임베딩 생성, 교내 혜택 검색, 마감 상태와 D-Day 계산."""

import re
from dataclasses import dataclass
from datetime import date

from openai import OpenAI
from pgvector import Vector

from app.config import settings
from app.db import connect
from app.schemas import BenefitCard, BenefitStatus

ALWAYS = "상시"
CHECK_REQUIRED = "원문 확인 필요"

# 공지에 쓰인 표현 → 학생들이 자주 쓰는 표현.
# 임베딩할 글에만 덧붙이며 DB 원문과 화면에는 나타나지 않는다.
# 수정한 뒤 scripts/ingest_csv.py를 실행하면 영향을 받는 행만 다시 임베딩된다.
SYNONYMS: list[tuple[str, tuple[str, ...]]] = [
    (r"TOEIC", ("토익",)),
    (r"TOEFL", ("토플",)),
    (r"OPIc", ("오픽",)),
    (r"IELTS", ("아이엘츠",)),
    (r"토스(?!트)", ("토익스피킹",)),
    (r"응시장학금", ("응시료 지원", "시험비 지원")),
    (r"주거안정장학금", ("월세 지원", "주거비 지원")),
    (r"전산실습실", ("컴퓨터실", "PC실")),
    (r"무선인터넷", ("와이파이",)),
    (r"통학버스", ("셔틀버스",)),
    (r"구내서점", ("교재 구매", "책 구입")),
]

CONTENT_PATTERN = re.compile(
    r"\[대상\](.*?)\n\[혜택\](.*?)\n\[신청방법\](.*?)\n\[비고\](.*)", re.DOTALL
)
# "세종 지원 가능 여부 원문 확인 필요"와 "세종 지원 여부 원문 확인 필요" 등을 함께 찾는다.
SEJONG_CHECK_PATTERN = re.compile(r"세종 지원\s*(?:가능\s*)?여부 원문 확인 필요")

# 최종 점수 = 코사인 유사도 + KEYWORD_WEIGHT * 질문 글자 겹침 비율(0~1).
# 짧은 한국어 질문은 임베딩만으로 순위가 흔들려 글자 일치를 함께 본다.
# 아래 값들은 대표 질문들로 측정해 정했다.
KEYWORD_WEIGHT = 0.2
# 마감 공지의 점수가 신청 가능한 공지보다 이만큼 더 높으면 "마감"으로 함께 보여준다.
CLOSED_MARGIN = 0.05
# 그때 최고 점수보다 이만큼 이상 뒤처지는 신청 가능 공지는 무관하다고 보고 뺀다.
UNRELATED_MARGIN = 0.10
MAX_CLOSED = 2


@dataclass(frozen=True)
class SearchHit:
    card: BenefitCard
    similarity: float  # 코사인 유사도
    score: float  # 순위를 정한 최종 점수
    deadline_date: date | None
    d_day: int | None  # 날짜가 있고 마감 전일 때만
    sejong_check_required: bool


def embedding_text(row: dict) -> str:
    """행 하나를 임베딩할 글로 만든다."""
    text = f"제목: {row['title']}\n분류: {row['category']}\n{row['content']}"
    extra: list[str] = []
    for pattern, words in SYNONYMS:
        if re.search(pattern, text, re.IGNORECASE):
            extra += [w for w in words if w not in text and w not in extra]
    return f"{text}\n관련어: {', '.join(extra)}" if extra else text


def embed(texts: list[str]) -> list[Vector]:
    # OpenAI 임베딩 API는 한 번에 최대 2,048건을 받는다. 현재 데이터는 약 100건이다.
    client = OpenAI(api_key=settings.openai_api_key)
    response = client.embeddings.create(
        model=settings.embedding_model,
        input=texts,
        dimensions=settings.embedding_dim,
    )
    vectors = [item.embedding for item in sorted(response.data, key=lambda d: d.index)]
    if len(vectors) != len(texts) or any(
        len(v) != settings.embedding_dim for v in vectors
    ):
        raise RuntimeError("임베딩 개수나 차원이 예상과 다릅니다.")
    return [Vector(v) for v in vectors]


def _bigrams(text: str) -> set[str]:
    """단어별 두 글자 조각. "응시료를"과 "응시료"처럼 조사가 달라도 겹친다."""
    return {
        word[i : i + 2]
        for word in re.findall(r"[가-힣a-z0-9]+", text.lower())
        for i in range(len(word) - 1)
    }


def deadline_info(
    deadline_text: str, deadline_date: date | None, today: date
) -> tuple[BenefitStatus, int | None]:
    """(상태, D-Day). 마감 당일은 신청 가능(D-0)으로 본다."""
    if deadline_date is not None:
        d_day = (deadline_date - today).days
        return ("open", d_day) if d_day >= 0 else ("closed", None)
    return ("always", None) if deadline_text == ALWAYS else ("check_required", None)


def _to_hit(row: dict, today: date) -> SearchHit:
    match = CONTENT_PATTERN.fullmatch(row["content"])
    if match is None:
        raise ValueError(f"{row['id']}: content 형식이 다릅니다.")
    target, benefit, how_to_apply, note = (part.strip() for part in match.groups())
    status, d_day = deadline_info(row["deadline_text"], row["deadline_date"], today)
    return SearchHit(
        card=BenefitCard(
            id=row["id"],
            category=row["category"],
            title=row["title"],
            deadline=row["deadline_text"],
            status=status,
            target=target,
            benefit=benefit,
            how_to_apply=how_to_apply,
            note=note,
            source_url=row["source_url"],
            updated_at=row["updated_at"],
        ),
        similarity=row["similarity"],
        score=row["score"],
        deadline_date=row["deadline_date"],
        d_day=d_day,
        sejong_check_required=bool(SEJONG_CHECK_PATTERN.search(row["content"])),
    )


# 데이터가 약 100건이라 조건에 맞는 행을 모두 가져와 점수를 매긴다.
SEARCH_SQL = """
SELECT id, category, title, deadline_text, deadline_date, content, source_url,
       updated_at, embedding_text,
       1 - (embedding <=> %(query)s::vector) AS similarity
FROM campus_benefits
WHERE %(category)s::text IS NULL OR category = %(category)s
"""


def search_campus_benefits(
    query: str,
    category: str | None = None,
    top_k: int = 5,
    today: date | None = None,
) -> list[SearchHit]:
    """질문과 관련 있는 공지를 점수가 높은 순서로 최대 top_k건 반환한다.

    신청 가능한 공지가 기본이다. 마감된 공지가 뚜렷하게 더 관련 있으면
    엉뚱한 공지로 답하지 않도록 status="closed"로 함께 반환한다.
    """
    today = today or date.today()
    query_vector = embed([query])[0]
    with connect() as conn:
        rows = conn.execute(
            SEARCH_SQL, {"query": query_vector, "category": category}
        ).fetchall()

    query_bigrams = _bigrams(query)
    for row in rows:
        shared = query_bigrams & _bigrams(row["embedding_text"])
        overlap = len(shared) / len(query_bigrams) if query_bigrams else 0.0
        row["score"] = row["similarity"] + KEYWORD_WEIGHT * overlap
    rows.sort(key=lambda r: r["score"], reverse=True)

    def is_closed(row: dict) -> bool:
        return row["deadline_date"] is not None and row["deadline_date"] < today

    available = [r for r in rows if not is_closed(r)]
    closed = [r for r in rows if is_closed(r)][:MAX_CLOSED]
    if available:
        minimum = available[0]["score"] + CLOSED_MARGIN
        closed = [r for r in closed if r["score"] >= minimum]
    if closed:
        cutoff = closed[0]["score"] - UNRELATED_MARGIN
        available = [r for r in available if r["score"] > cutoff]

    selected = sorted(closed + available, key=lambda r: r["score"], reverse=True)
    return [_to_hit(row, today) for row in selected[:top_k]]
