"""/api/chat 요청·응답 스키마 (프론트엔드-백엔드 계약).

- 목록 필드는 값이 없어도 null이 아니라 항상 []로 내려간다.
- 날짜는 "YYYY-MM-DD" 문자열로 직렬화된다.
"""

from datetime import date
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    Field,
    StringConstraints,
    computed_field,
    model_validator,
)

# javascript: 같은 링크가 화면에 전달되지 않도록 http(s)만 허용한다.
HttpLink = Annotated[str, StringConstraints(pattern=r"^https?://")]
Won = Annotated[int, Field(ge=0)]
# 0 = 오늘 마감. 이미 마감된 항목에는 음수 대신 배지를 만들지 않거나 null을 쓴다.
DDay = Annotated[int, Field(ge=0)]

# open: 신청 가능 / closed: 마감 / always: 상시 / check_required: 원문 확인 필요
BenefitStatus = Literal["open", "closed", "always", "check_required"]
# confirmed: 일정 확정 / always: 상시시험 / check_required: 공식 일정 확인 필요
ScheduleStatus = Literal["confirmed", "always", "check_required"]
SourceType = Literal["hrdk_official", "school_rag", "web_search"]

SOURCE_LABELS: dict[SourceType, str] = {
    "hrdk_official": "[HRDK 공식]",
    "school_rag": "[학교 공지 RAG]",
    "web_search": "[실시간 웹 검색]",
}


class ChatRequest(BaseModel):
    session_id: str | None = Field(default=None, max_length=64)  # 첫 질문은 null
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]


class BenefitCard(BaseModel):
    """교내 혜택 공지 1건."""

    id: str
    category: str
    title: str
    deadline: str  # "YYYY-MM-DD" | "상시" | "원문 확인 필요"
    status: BenefitStatus
    target: str
    benefit: str
    how_to_apply: str
    note: str = ""
    source_url: HttpLink
    updated_at: date


class CostCard(BaseModel):
    """예상 실부담액. 필기·실기처럼 비용이 나뉘면 단계별로 한 장씩 만든다."""

    item_name: str
    official_fee: Won
    # null = 확인 안 됨(계산에서 제외), 0 = 지원 없음
    school_support: Won | None = None
    government_support: Won | None = None
    condition: str = ""  # 예: "TOEIC 800점 이상 취득 시"

    @computed_field
    @property
    def out_of_pocket(self) -> int:
        support = (self.school_support or 0) + (self.government_support or 0)
        return max(self.official_fee - support, 0)

    @computed_field
    @property
    def saved_amount(self) -> int:
        return self.official_fee - self.out_of_pocket


class DateRange(BaseModel):
    start: date
    end: date

    @model_validator(mode="after")
    def check_order(self) -> "DateRange":
        if self.end < self.start:
            raise ValueError("end는 start보다 빠를 수 없습니다.")
        return self


class ExamRound(BaseModel):
    """시험 한 회차의 한 단계(필기, 실기, 1차 등)."""

    round: str  # 예: "2026년 3회"
    stage: str  # 예: "필기"
    registration_periods: list[DateRange] = Field(default_factory=list)
    exam_start: date | None = None
    exam_end: date | None = None
    result_date: date | None = None
    d_day: DDay | None = None  # 접수 마감까지 남은 날, 마감됐으면 null


class ExamCard(BaseModel):
    """자격증 시험 일정."""

    name: str
    schedule_status: ScheduleStatus
    rounds: list[ExamRound] = Field(default_factory=list)
    source_url: HttpLink

    @model_validator(mode="after")
    def check_rounds(self) -> "ExamCard":
        # 확정되지 않은 날짜가 확정 일정처럼 노출되는 것을 막는다.
        if (self.schedule_status == "confirmed") != bool(self.rounds):
            raise ValueError("rounds는 confirmed일 때만, 1건 이상 있어야 합니다.")
        return self


class DdayBadge(BaseModel):
    """마감 전인 교내 혜택의 D-Day. 값은 app/rag.py에서 계산한다."""

    benefit_id: str
    deadline: date
    d_day: DDay


class Source(BaseModel):
    type: SourceType
    title: str
    url: HttpLink

    @computed_field
    @property
    def label(self) -> str:
        return SOURCE_LABELS[self.type]


class QuickAction(BaseModel):
    label: str  # 버튼에 표시할 문구
    prompt: str  # 클릭 시 message로 보낼 질문


class ChatResponse(BaseModel):
    session_id: str
    response_id: str
    answer: str
    benefit_cards: list[BenefitCard] = Field(default_factory=list)
    cost_cards: list[CostCard] = Field(default_factory=list)
    exam_cards: list[ExamCard] = Field(default_factory=list)
    dday_badges: list[DdayBadge] = Field(default_factory=list)
    sources: list[Source] = Field(default_factory=list)
    quick_actions: list[QuickAction] = Field(default_factory=list)
    called_tools: list[str] = Field(default_factory=list)
    chart_image: str | None = None  # 이미지 URL 또는 base64 data URI
