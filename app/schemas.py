"""/api/chat, /api/recommend 요청·응답 형식 (프론트엔드-백엔드 계약).

- 목록은 값이 없어도 null이 아니라 항상 []로 보낸다.
- 날짜는 "YYYY-MM-DD" 문자열로 보낸다.
"""

from datetime import date

from pydantic import BaseModel, Field


# ─────────────────────────────────────────────
# 요청
# ─────────────────────────────────────────────
class ChatRequest(BaseModel):
    session_id: str | None = None  # 첫 질문은 null
    message: str = Field(min_length=1, max_length=1000)
    department: str | None = Field(default=None, max_length=30)  # 자격증 버튼을 고를 때만 쓴다


# ─────────────────────────────────────────────
# 응답에 들어가는 카드와 버튼
# ─────────────────────────────────────────────
class BenefitCard(BaseModel):
    """교내 혜택 공지 1건."""

    id: str
    category: str
    title: str
    deadline: str  # "YYYY-MM-DD" | "상시" | "원문 확인 필요"
    status: str  # open(신청 가능) | closed(마감) | always(상시) | check_required(원문 확인 필요)
    target: str
    benefit: str
    how_to_apply: str
    note: str = ""
    source_url: str
    updated_at: date


class CostCard(BaseModel):
    """예상 실부담액. make_cost_card()로 만든다."""

    item_name: str
    official_fee: int = Field(ge=0)
    school_support: int | None = Field(default=None, ge=0)  # null = 확인 안 됨, 0 = 지원 없음
    government_support: int | None = Field(default=None, ge=0)
    condition: str = ""  # 예: "TOEIC 800점 이상 취득 시"
    out_of_pocket: int = Field(ge=0)  # 실부담액
    saved_amount: int = Field(ge=0)  # 절약액


class DateRange(BaseModel):
    start: date
    end: date


class ExamRound(BaseModel):
    """시험 한 회차의 한 단계(필기, 실기, 1차 등)."""

    round: str  # 예: "2026년 3회"
    stage: str  # 예: "필기"
    registration_periods: list[DateRange] = []
    exam_start: date | None = None
    exam_end: date | None = None
    result_date: date | None = None
    d_day: int | None = Field(default=None, ge=0)  # 접수 마감까지 남은 날, 마감됐으면 null


class ExamCard(BaseModel):
    """자격증 시험 일정."""

    name: str
    schedule_status: str  # confirmed(확정) | always(상시시험) | check_required(확인 필요)
    rounds: list[ExamRound] = []  # confirmed일 때만 채운다
    source_url: str


class DdayBadge(BaseModel):
    """마감 전인 교내 혜택의 D-Day."""

    benefit_id: str
    deadline: date
    d_day: int = Field(ge=0)  # 0 = 오늘 마감


class UpcomingBenefit(BaseModel):
    """지난 일정으로 보아 곧 다시 열릴 수 있는 혜택. 확정된 일정이 아니다."""

    card: BenefitCard  # 지난 공지
    expected_month: int  # 예상하는 달. 예: 3


class Source(BaseModel):
    """출처 배지. make_source()로 만든다."""

    type: str  # hrdk_official | school_rag | web_search | official_site
    title: str
    url: str = Field(pattern="^https?://")
    label: str


class QuickAction(BaseModel):
    label: str  # 버튼에 표시할 문구
    prompt: str  # 클릭하면 message로 보낼 질문


# ─────────────────────────────────────────────
# 응답
# ─────────────────────────────────────────────
class ChatResponse(BaseModel):
    session_id: str
    response_id: str
    answer: str
    benefit_cards: list[BenefitCard] = []
    upcoming_benefits: list[UpcomingBenefit] = []  # 질문과 관련 있는 것만, 예상 시기 순서
    cost_cards: list[CostCard] = []
    exam_cards: list[ExamCard] = []
    dday_badges: list[DdayBadge] = []
    sources: list[Source] = []
    quick_actions: list[QuickAction] = []
    called_tools: list[str] = []
    chart_image: str | None = None  # 이미지 URL 또는 base64


# ─────────────────────────────────────────────
# 맞춤 혜택 (/api/recommend)
# ─────────────────────────────────────────────
class RecommendRequest(BaseModel):
    """학생이 고른 정보. 이름과 학번은 받지 않고, 서버에 저장하지도 않는다."""

    grade: int = Field(ge=1, le=5)  # 건축디자인전공은 5년제
    department: str = Field(min_length=1, max_length=30)
    interests: list[str] = Field(default=[], max_length=6)


class RecommendedBenefit(BaseModel):
    card: BenefitCard
    reason: str  # 추천 이유
    check: str = ""  # 신청 전에 확인할 조건
    interest_match: bool  # 관심 분야와 맞는지
    department_match: bool  # 내 학과만 받는 공지인지


class RecommendResponse(BaseModel):
    greeting: str  # 홍이가 먼저 건네는 말
    benefits: list[RecommendedBenefit] = []  # 보여줄 순서대로 정렬되어 있다
    dday_badges: list[DdayBadge] = []


# ─────────────────────────────────────────────
# 카드를 만드는 함수
# ─────────────────────────────────────────────
def make_cost_card(
    item_name, official_fee, school_support=None, government_support=None, condition=""
):
    """실부담액 = 정식 응시료 - (교내 지원 + 정부 지원). 0원보다 작아지지 않는다."""
    # 확인되지 않은 지원금(None)은 0원으로 계산한다.
    support = (school_support or 0) + (government_support or 0)
    out_of_pocket = max(official_fee - support, 0)
    return CostCard(
        item_name=item_name,
        official_fee=official_fee,
        school_support=school_support,
        government_support=government_support,
        condition=condition,
        out_of_pocket=out_of_pocket,
        saved_amount=official_fee - out_of_pocket,
    )


SOURCE_LABELS = {
    "hrdk_official": "[HRDK 공식]",
    "school_rag": "[학교 공지 RAG]",
    "web_search": "[실시간 웹 검색]",
    "official_site": "[공식 사이트]",  # 공식 공지에서 미리 확인해 둔 내용
}


def make_source(source_type, title, url):
    """출처 종류에 맞는 배지 문구를 붙인다."""
    return Source(type=source_type, title=title, url=url, label=SOURCE_LABELS[source_type])
