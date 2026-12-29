"""교내 혜택 검색(RAG의 Retrieval 단계).

검색 순서: ① 질문 임베딩 → ② DB에서 유사도 계산 → ③ 글자 겹침 점수 더하기 → ④ 마감 처리
"""

import re
from datetime import date

from openai import OpenAI
from pgvector import Vector

from app.config import EMBEDDING_DIM, EMBEDDING_MODEL, OPENAI_API_KEY
from app.db import connect
from app.schemas import BenefitCard

# 공지에 쓰인 말 → 학생들이 자주 쓰는 말.
# 임베딩할 글에만 덧붙이고, DB 원문과 화면에는 나타나지 않는다.
# 수정한 뒤 scripts/ingest_csv.py를 실행하면 관련된 공지만 다시 임베딩된다.
SYNONYMS = {
    "TOEIC": ["토익"],
    "TOEFL": ["토플"],
    "OPIc": ["오픽"],
    "IELTS": ["아이엘츠"],
    "토스": ["토익스피킹"],
    "응시장학금": ["응시료 지원", "시험비 지원"],
    "주거안정장학금": ["월세 지원", "주거비 지원"],
    "전산실습실": ["컴퓨터실", "PC실"],
    "무선인터넷": ["와이파이"],
    "통학버스": ["셔틀버스"],
    "구내서점": ["교재 구매", "책 구입"],
}

# 아래 기준값은 대표 질문들로 검색해 보고 정했다.
KEYWORD_WEIGHT = 0.2  # 글자 겹침 점수를 얼마나 반영할지
CLOSED_MARGIN = 0.05  # 마감 공지가 이만큼 더 관련 있으면 "마감"으로 함께 보여준다
UNRELATED_MARGIN = 0.10  # 이때 1위보다 이만큼 낮은 공지는 관련 없다고 보고 뺀다
MAX_CLOSED = 2  # 함께 보여줄 마감 공지 수


# ─────────────────────────────────────────────
# 1. 임베딩
# ─────────────────────────────────────────────
def make_embedding_text(row):
    """공지 1건을 임베딩할 글로 만든다. 필요하면 관련어를 덧붙인다."""
    text = f"제목: {row['title']}\n분류: {row['category']}\n{row['content']}"
    related_words = []
    for word, synonyms in SYNONYMS.items():
        if word.lower() in text.lower():
            for synonym in synonyms:
                if synonym not in text and synonym not in related_words:
                    related_words.append(synonym)
    if related_words:
        text += "\n관련어: " + ", ".join(related_words)
    return text


def embed(texts):
    """글 목록을 벡터 목록으로 바꾼다."""
    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.embeddings.create(
        model=EMBEDDING_MODEL, input=texts, dimensions=EMBEDDING_DIM
    )
    return [Vector(item.embedding) for item in response.data]


# ─────────────────────────────────────────────
# 2. 점수 계산과 마감 처리
# ─────────────────────────────────────────────
def two_letter_pieces(text):
    """글을 두 글자씩 자른다. 예: "응시료" → {"응시", "시료"}

    "응시료를"과 "응시료"처럼 조사가 달라도 겹치는 부분을 찾을 수 있다.
    """
    pieces = set()
    for word in re.findall(r"[가-힣a-z0-9]+", text.lower()):
        for i in range(len(word) - 1):
            pieces.add(word[i : i + 2])
    return pieces


def keyword_score(question, text):
    """질문의 두 글자 조각 중 공지에도 있는 비율(0~1)."""
    question_pieces = two_letter_pieces(question)
    if not question_pieces:
        return 0
    shared = question_pieces & two_letter_pieces(text)
    return len(shared) / len(question_pieces)


def get_status(row, today):
    """(신청 상태, D-Day)를 구한다. 마감 당일은 신청 가능(D-0)이다."""
    if row["deadline_date"]:
        d_day = (row["deadline_date"] - today).days
        if d_day >= 0:
            return "open", d_day
        return "closed", None
    if row["deadline_text"] == "상시":
        return "always", None
    return "check_required", None


def select_rows(rows, today):
    """점수가 높은 순서로 정렬된 공지 중 보여줄 것만 고른다."""
    available = []
    closed = []
    for row in rows:
        status, _ = get_status(row, today)
        if status == "closed":
            closed.append(row)
        else:
            available.append(row)

    # 마감 공지는 신청 가능한 공지보다 뚜렷하게 더 관련 있을 때만 보여준다.
    closed = closed[:MAX_CLOSED]
    if available:
        best = available[0]["score"]
        closed = [row for row in closed if row["score"] >= best + CLOSED_MARGIN]

    # 마감 공지가 1위라면, 점수가 많이 낮은 공지는 관련 없는 것으로 보고 뺀다.
    if closed:
        best = closed[0]["score"]
        available = [row for row in available if row["score"] > best - UNRELATED_MARGIN]

    return sorted(closed + available, key=lambda row: row["score"], reverse=True)


# ─────────────────────────────────────────────
# 3. 검색
# ─────────────────────────────────────────────
def split_content(content):
    """본문을 [대상], [혜택], [신청방법], [비고] 네 부분으로 나눈다."""
    parts = re.split(r"\[대상\]|\[혜택\]|\[신청방법\]|\[비고\]", content)
    if len(parts) != 5:  # 맨 앞의 빈 글 1개 + 네 부분
        raise ValueError("본문이 [대상] [혜택] [신청방법] [비고] 형식이 아닙니다.")
    return [part.strip() for part in parts[1:]]


def needs_sejong_check(content):
    """세종캠퍼스 지원 여부를 원문에서 확인해야 하는 공지인지 알려준다."""
    return "세종 지원" in content and "여부 원문 확인 필요" in content


def make_result(row, today):
    """DB에서 읽은 공지 1건을 검색 결과로 만든다."""
    target, benefit, how_to_apply, note = split_content(row["content"])
    status, d_day = get_status(row, today)
    card = BenefitCard(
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
    )
    return {
        "card": card,
        "d_day": d_day,
        "similarity": row.get("similarity"),  # 마감일로 찾은 공지에는 점수가 없다
        "score": row.get("score"),
        "sejong_check_required": needs_sejong_check(row["content"]),
    }


def search_campus_benefits(question, category=None, top_k=5, today=None):
    """질문과 관련 있는 공지를 점수가 높은 순서로 최대 top_k건 돌려준다."""
    today = today or date.today()

    # ① 질문을 벡터로 바꾼다.
    question_vector = embed([question])[0]

    # ② 코사인 유사도를 구한다. 공지가 약 100건이라 모두 가져와 비교한다.
    sql = "SELECT *, 1 - (embedding <=> %s) AS similarity FROM campus_benefits"
    params = [question_vector]
    if category:
        sql += " WHERE category = %s"
        params.append(category)
    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()

    # ③ 최종 점수 = 유사도 + 0.2 × 글자 겹침 비율
    for row in rows:
        overlap = keyword_score(question, row["embedding_text"])
        row["score"] = row["similarity"] + KEYWORD_WEIGHT * overlap
    rows.sort(key=lambda row: row["score"], reverse=True)

    # ④ 마감 공지를 처리하고 상위 top_k건을 고른다.
    return [make_result(row, today) for row in select_rows(rows, today)[:top_k]]


def list_open_benefits(category=None, today=None):
    """마감일이 남은 공지를 마감이 가까운 순서로 모두 돌려준다.

    "지금 신청 가능한 것"은 글의 비슷함이 아니라 날짜로 정해지므로 임베딩을 쓰지 않는다.
    """
    today = today or date.today()
    sql = "SELECT * FROM campus_benefits WHERE deadline_date >= %s"
    params = [today]
    if category:
        sql += " AND category = %s"
        params.append(category)
    sql += " ORDER BY deadline_date, id"
    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [make_result(row, today) for row in rows]
