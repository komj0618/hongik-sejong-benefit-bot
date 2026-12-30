"""맞춤 혜택: 학생 정보에 맞는 혜택을 골라, 묻기 전에 먼저 알려준다.

모델은 공지에서 학기·학과 조건을 읽고 추천 이유를 쓴다.
조건 비교, 마감일, 순서, 인사말의 숫자는 Python이 정한다.
"""

import json
from datetime import date

from openai import OpenAI
from pydantic import BaseModel

from app.config import OPENAI_API_KEY, OPENAI_MODEL, REASONING_EFFORT
from app.rag import list_open_benefits
from app.schemas import DdayBadge, RecommendedBenefit, RecommendResponse

CATEGORY_NAMES = {
    "교내_장학": "장학금",
    "교내_비교과": "비교과 프로그램",
    "교내_복지": "복지 혜택",
}

# 세종캠퍼스 학과. 학교 홈페이지 조직도에서 확인했다. (2026-12-30)
# static/index.html의 학과 선택 목록과 이름이 같아야 한다.
DEPARTMENTS = [
    "나노반도체공학과", "조선해양모빌리티공학과", "AI기계융합공학과", "전자전기융합공학과",
    "소프트웨어융합학과", "바이오화학융합공학과", "건축공학전공", "건축디자인전공",
    "자율전공(AID융합과기대)", "게임소프트웨어전공", "게임그래픽디자인전공", "글로벌경영전공",
    "회계학전공", "금융보험학전공", "디자인컨버전스학부", "영상·애니메이션학부",
    "광고홍보학부", "산업스포츠학과", "스포츠지도학과", "캠퍼스자율전공(세종)",
]  # fmt: skip
INTERESTS = ["장학금·지원금", "공모전·대외활동", "취업·진로", "창업", "어학·자격증", "개발·AI"]

RULES = """
너는 홍익대학교 세종캠퍼스 학생에게 맞는 혜택을 고르는 도우미다. 오늘은 {today}이다.
학생은 세종캠퍼스에 다니는 학부 재학생이다. 공지마다 지원 대상(target)을 학생 정보와 비교해 results에 하나씩 모두 적는다.

- min_semesters: 공지가 요구하는 최소 이수·등록 학기 수. "4학기 이수"나 "3학년 이상(4학기 등록)"은 4, "2학년 이상"은 2. 학년이나 학기 조건이 없으면 0. 학생과 비교하지 말고 공지에 적힌 대로만 읽는다.
- only_departments: 특정 대학이나 학과만 받는 공지면 받는 학과를 [학과 목록]의 이름 그대로 모두 적는다. 학생과 비교하지 말고 공지에 적힌 대로만 읽는다. 학과 조건이 없으면 빈 목록. "디자인융합"은 디자인컨버전스학부, "영상애니"는 영상·애니메이션학부다.
- interest_match: 공지의 핵심 내용이 학생이 고른 관심 분야면 true. "장학금·지원금"은 교내_장학 공지만 해당한다. 곁들여진 혜택만 관련 있거나 관심 분야를 고르지 않았으면 false.
- reason: 이 학생에게 추천하는 이유를 25자 안팎의 존댓말 한 문장으로 쓴다. 학생 정보와 공지에 있는 내용만 쓰고, 학과는 학생이 고른 이름으로 쓴다. 확인할 수 없는 조건이 있으면 받을 수 있다고 단정하지 말고 "예비창업자라면"처럼 쓴다. 예: "세종캠퍼스 재학생을 위한 어학시험 장학금이에요."
- check: 신청 전에 확인할 가장 중요한 조건을 25자 안팎으로 쓴다. 공지에 있는 것만 쓰고, 없으면 빈 글자. 예: "평점 3.0 이상, 66학점 이상"

[학과 목록]
{departments}
"""


class Judgement(BaseModel):
    """모델이 공지 1건에서 읽은 조건과 추천 이유."""

    id: str
    min_semesters: int
    only_departments: list[str]
    interest_match: bool
    reason: str
    check: str


class Judgements(BaseModel):
    results: list[Judgement]


# 학생 정보와 공지가 같으면 저장한 판단을 다시 쓴다. 날짜나 공지가 바뀌면 새로 판단한다.
cache = {}


def judge_benefits(profile, benefits):
    """모델에게 공지마다 조건과 추천 이유를 묻는다. {공지 id: 판단}을 돌려준다."""
    items = []
    for benefit in benefits:
        card = benefit["card"]
        items.append(
            {
                "id": card.id,
                "category": card.category,
                "title": card.title,
                "target": card.target,
                "benefit": card.benefit,
            }
        )
    student = {
        "학년": f"{profile.grade}학년",
        "학과": profile.department,
        "관심 분야": profile.interests,
    }
    question = json.dumps({"학생": student, "공지": items}, ensure_ascii=False)

    key = (date.today(), question)
    if key not in cache:
        client = OpenAI(api_key=OPENAI_API_KEY, timeout=30, max_retries=1)
        response = client.responses.parse(
            model=OPENAI_MODEL,
            reasoning={"effort": REASONING_EFFORT},
            instructions=RULES.format(
                today=date.today(), departments=", ".join(DEPARTMENTS)
            ),
            input=question,
            text_format=Judgements,
        )
        if response.output_parsed is None:
            raise ValueError("모델이 양식에 맞는 답변을 주지 않았습니다.")
        cache[key] = {item.id: item for item in response.output_parsed.results}
    return cache[key]


def count_semesters(grade, today):
    """이번 학기까지 마치면 최대 몇 학기를 이수하는지 구한다. 예: 12월의 2학년은 4학기"""
    is_first_semester = 3 <= today.month <= 8
    return grade * 2 - 1 if is_first_semester else grade * 2


def make_greeting(grade, picked):
    """홍이가 먼저 건네는 말. picked는 보여줄 순서대로 정렬된 혜택이다."""
    hello = f"{grade}학년이시네요."
    if not picked:
        return f"{hello} 지금은 딱 맞는 혜택이 없어요. 궁금한 혜택을 물어보세요."
    d_day = picked[0]["d_day"]
    name = CATEGORY_NAMES.get(picked[0]["card"].category, "혜택")
    when = "오늘" if d_day == 0 else f"{d_day}일 뒤"
    # "장학금이", "복지 혜택이", "비교과 프로그램이": 모두 받침이 있어 "이"를 붙인다.
    return f"{hello} {when} 마감되는 {name}이 있어요."


def recommend(profile):
    """학생에게 맞는 혜택을 내 학과·관심 분야 먼저, 그다음 마감이 가까운 순서로 돌려준다."""
    benefits = list_open_benefits()  # 마감 전 공지만, 마감이 가까운 순서
    judgements = judge_benefits(profile, benefits) if benefits else {}

    # 모델은 공지의 조건만 읽고, 학생과 맞는지는 Python이 비교한다. (docs/troubleshooting.md 18번)
    semesters = count_semesters(profile.grade, date.today())
    picked = []
    for benefit in benefits:
        judgement = judgements.get(benefit["card"].id)
        if judgement is None:  # 모델이 빠뜨린 공지는 숨기지 않고 확인하라고 알린다
            judgement = Judgement(
                id=benefit["card"].id,
                min_semesters=0,
                only_departments=[],
                interest_match=False,
                reason="지원 대상인지 확인해 보세요.",
                check="",
            )
        departments = judgement.only_departments
        department_ok = not departments or profile.department in departments
        if department_ok and semesters >= judgement.min_semesters:
            # 특정 학과만 받는 공지인데 여기까지 왔으면 내 학과 공지다.
            picked.append({**benefit, "judgement": judgement, "my_department": bool(departments)})
    # sort는 같은 값의 순서를 바꾸지 않으므로, 각각 마감이 가까운 순서가 유지된다.
    picked.sort(
        key=lambda item: not (item["my_department"] or item["judgement"].interest_match)
    )

    recommended = []
    dday_badges = []
    for item in picked:
        card = item["card"]
        recommended.append(
            RecommendedBenefit(
                card=card,
                reason=item["judgement"].reason,
                check=item["judgement"].check,
                interest_match=item["judgement"].interest_match,
                department_match=item["my_department"],
            )
        )
        dday_badges.append(
            DdayBadge(benefit_id=card.id, deadline=card.deadline, d_day=item["d_day"])
        )
    return RecommendResponse(
        greeting=make_greeting(profile.grade, picked),
        benefits=recommended,
        dday_badges=dday_badges,
    )
