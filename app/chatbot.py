"""챗봇: 질문 → 도구 호출(검색) → 답변 → 화면에 보낼 카드 만들기."""

import json
import re
import time
import uuid
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel

from app.certificates import choose_certificates
from app.config import OPENAI_API_KEY, OPENAI_MODEL, REASONING_EFFORT
from app.db import connect
from app.hrdk import QNET_URL, get_exam_info, make_hrdk_cards, search_certificates
from app.mcp_config import HRDK_QUAL_ENABLED
from app.prompts import make_instructions
from app.rag import list_open_benefits, list_upcoming_benefits, search_campus_benefits
from app.schemas import (
    ChatResponse,
    DdayBadge,
    QuickAction,
    UpcomingBenefit,
    make_cost_card,
    make_source,
)
from app.web_search import is_found_amount, search_web

MAX_TOOL_ROUNDS = 3  # 도구를 끝없이 부르지 않게 막는다
SEJONG_NOTICE = "세종 지원 가능 여부 원문 확인 필요"

# 모델에게 알려줄 도구 설명
TOOLS = [
    {
        "type": "function",
        "name": "search_campus_benefits",
        "description": "세종캠퍼스 교내 혜택(장학금, 비교과, 복지) 공지를 검색한다. "
        "자격증의 정식 응시료, 시험 일정, 합격률은 여기에 없다.",
        "strict": True,  # 아래 형식에 맞는 인자만 만들게 한다
        "parameters": {
            "type": "object",
            "properties": {
                # 학교 이름 같은 말이 섞이면 정답 공지의 순위가 밀린다. (docs/troubleshooting.md 9번)
                "question": {
                    "type": "string",
                    "description": "찾을 혜택의 핵심어 2~4개. 학교 이름과 '혜택', '공지', "
                    "'안내', '신청 방법' 같은 일반적인 말은 넣지 않는다. 예: '토익 응시료 지원'",
                },
                "category": {
                    "type": ["string", "null"],
                    "enum": ["교내_장학", "교내_비교과", "교내_복지", None],
                    "description": "'복지 혜택 알려줘'처럼 분류 전체를 물을 때만 고른다. "
                    "구체적인 혜택을 찾을 때는 null.",
                },
            },
            "required": ["question", "category"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "list_open_benefits",
        "description": "마감일이 남은 교내 혜택을 마감이 가까운 순서로 모두 가져온다. "
        "'지금 신청 가능한 장학금', '마감 임박한 혜택'처럼 신청 가능한 목록을 물을 때 쓴다.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "category": {
                    "type": ["string", "null"],
                    "enum": ["교내_장학", "교내_비교과", "교내_복지", None],
                    "description": "장학금, 비교과, 복지 중 하나만 물었을 때 고른다. "
                    "그 밖에는 null.",
                },
            },
            "required": ["category"],
            "additionalProperties": False,
        },
    },
]

EXAM_TOOL = {
    "type": "function",
    "name": "get_exam_info",
    "description": "국가자격증의 정식 응시료, 시험 일정, 합격률을 HRDK에서 조회한다. "
    "세무사, 감정평가사, 손해평가사, 물류관리사 같은 전문자격도 여기에 있다.",
    "strict": True,
    "parameters": {
        "type": "object",
        "properties": {
            "exam_name": {
                "type": "string",
                "description": "줄이지 않은 정식 시험 이름 하나. 예: '정처기'는 '정보처리기사'",
            },
            "items": {
                "type": "array",
                "items": {"type": "string", "enum": ["fee", "schedule", "pass_rate"]},
                "description": "질문한 것만 고른다. fee: 응시료, schedule: 일정, pass_rate: 합격률",
            },
        },
        "required": ["exam_name", "items"],
        "additionalProperties": False,
    },
}
CERTIFICATE_TOOL = {
    "type": "function",
    "name": "search_certificates",
    "description": "전공이나 분야와 관련된 국가자격증에 어떤 것이 있는지 HRDK에서 찾는다. "
    "'컴퓨터공학과 관련 자격증 알려줘', '디자인 자격증 뭐 있어?'처럼 자격증을 추천받고 싶을 때 쓴다.",
    "strict": True,
    "parameters": {
        "type": "object",
        "properties": {
            # HRDK는 자격증 이름과 직무 분야에서 이 낱말을 찾는다.
            "keywords": {
                "type": "array",
                "items": {"type": "string"},
                "description": "찾을 직무 분야 1~2개. 정보통신, 디자인, 예술, 경영, 화학, 환경, 안전관리, "
                "전기, 기계, 재료, 식품, 섬유, 농림어업, 스포츠, 관광 중에서 고른다. "
                "건설 분야는 종목이 많으므로 '건축', '토목', '조경'처럼 좁혀서 쓴다. "
                "예: 컴퓨터공학은 ['정보통신'], 디자인은 ['디자인'], 바이오화학은 ['화학', '바이오']",
            },
        },
        "required": ["keywords"],
        "additionalProperties": False,
    },
}
WEB_TOOLS = [
    {
        "type": "function",
        "name": "search_web",
        "description": "공식 사이트를 웹에서 검색한다. HRDK에 없는 시험(토익, 오픽, 컴퓨터활용능력, "
        "SQLD, 한국사 등)의 정식 응시료나, 정부·지자체 지원처럼 학교 밖의 정보를 찾을 때 쓴다.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "검색할 내용. 예: '토익 정기시험 정식 응시료'",
                },
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "type": "function",
        "name": "calculate_cost",
        "description": "search_web으로 찾은 정식 응시료에서 학교 지원금을 뺀 예상 실부담액을 계산한다. "
        "get_exam_info로 조회한 시험은 이미 계산되어 있으므로 쓰지 않는다.",
        "strict": True,
        "parameters": {
            "type": "object",
            "properties": {
                "item_name": {"type": "string", "description": "시험 이름. 예: '토익'"},
                "official_fee": {"type": "integer", "description": "정식 응시료(원)"},
                "cases": {
                    "type": "array",
                    "description": "공지에 적힌 이 시험의 지원 구간을 모두 넣는다. "
                    "예: 700/800/900점 2/3/4만원이면 구간 3개",
                    "items": {
                        "type": "object",
                        "properties": {
                            "min_score": {
                                "type": ["integer", "null"],
                                "description": "이 구간의 최저 점수. IH처럼 숫자가 아니면 null",
                            },
                            "school_support": {
                                "type": "integer",
                                "description": "이 구간의 학교 지원금(원)",
                            },
                            "condition": {
                                "type": "string",
                                "description": "점수 조건만 짧게. 예: 'TOEIC 800점 이상 취득 시'",
                            },
                        },
                        "required": ["min_score", "school_support", "condition"],
                        "additionalProperties": False,
                    },
                },
                "my_score": {
                    "type": ["integer", "null"],
                    "description": "학생이 말한 점수. 말하지 않았거나 숫자가 아니면 null",
                },
            },
            "required": ["item_name", "official_fee", "cases", "my_score"],
            "additionalProperties": False,
        },
    },
]
TOOLS += WEB_TOOLS
if HRDK_QUAL_ENABLED:
    TOOLS += [EXAM_TOOL, CERTIFICATE_TOOL]

# 첫 화면의 자격증 버튼을 누르면 어떤 자격증인지 먼저 묻는다.
# 모델에게 맡겼더니 묻지 않고 정보처리기사로 답할 때가 있어서 Python이 묻는다.
# 왼쪽은 static/index.html의 data-prompt와 같아야 한다.
ASK_NAME_FIRST = {"자격증 응시료 알려줘": "응시료", "자격증 합격률 알려줘": "합격률"}
ASK_NAME = "어떤 자격증에 대한 정보가 필요하신가요?"

# 곧 열릴 수 있는 혜택을 주제별로 고를 때, 제목과 혜택에서 찾을 말
TOPIC_WORDS = {
    "취업": ["취업", "채용", "임용", "인턴", "면접"],
    "교육": ["교육", "특강", "강좌", "캠프", "Camp", "CAMP", "SCHOOL"],
}

# 대화별로 기억할 내용. 서버를 다시 시작하면 지워진다.
# 예: {"대화 번호": {"response_id": "resp_...", "found": {"공지 id": 검색 결과}}}
sessions = {}


class ModelAnswer(BaseModel):
    """모델이 채울 답변 양식. 공지 내용은 id만 받고 카드는 DB 값으로 만든다."""

    answer: str
    benefit_ids: list[str]
    upcoming_topic: Literal["장학", "취업", "교육", "없음"]
    quick_actions: list[QuickAction]


# ─────────────────────────────────────────────
# 1. 도구 실행
# ─────────────────────────────────────────────
def choose_cases(cases, my_score):
    """학생의 점수에 맞는 지원 구간 하나를 고른다. 점수를 모르면 모든 구간을 돌려준다.

    모델에게 맡겼더니 750점을 "700점 이상" 구간에서 빠뜨려서 Python이 고른다.
    """
    if my_score is None or any(case["min_score"] is None for case in cases):
        return cases
    passed = [case for case in cases if my_score >= case["min_score"]]
    if not passed:
        return [{"school_support": 0, "condition": f"{my_score}점은 지원 기준에 미달"}]
    return [max(passed, key=lambda case: case["min_score"])]


def run_tool(name, arguments, found, collected):
    """모델이 요청한 도구를 실행하고 결과를 글자로 돌려준다.

    카드를 만들 때 쓰도록 찾은 공지는 found에, 나머지 결과는 collected에 모아 둔다.
    """
    args = json.loads(arguments)
    if name == "get_exam_info":
        results = get_exam_info(args["exam_name"], args["items"])
        collected["exams"].append(results)
        return json.dumps(results, ensure_ascii=False)

    if name == "search_certificates":
        results = search_certificates(args["keywords"])
        if results is None:
            return "HRDK 서버에 연결하지 못했습니다."
        if results:
            source = make_source("hrdk_official", "국가자격증 종목 정보", QNET_URL)
            if source not in collected["hrdk_sources"]:
                collected["hrdk_sources"].append(source)
        return json.dumps(results, ensure_ascii=False)

    if name == "search_web":
        try:
            result = search_web(args["query"])
        except Exception as e:
            print(f"[웹 검색 실패] {type(e).__name__}: {e}")
            return "웹 검색에 실패했습니다."
        collected["web_sources"] += result["sources"]
        return result["text"]

    if name == "calculate_cost":
        # 모델이 기억으로 만든 금액이 아니라 웹에서 찾은 금액일 때만 계산한다.
        if not is_found_amount(args["official_fee"]):
            return "웹에서 찾은 금액이 아니라서 계산하지 않았습니다. search_web으로 먼저 찾으세요."
        cards = []
        for case in choose_cases(args["cases"], args["my_score"]):
            card = make_cost_card(
                args["item_name"],
                args["official_fee"],
                school_support=case["school_support"],
                condition=case["condition"],
            )
            cards.append(card.model_dump())
            collected["cost_cards"].append(card)
        return json.dumps(cards, ensure_ascii=False)

    if name == "list_open_benefits":
        results = list_open_benefits(args["category"])
        if not results and args["category"]:
            # 복지처럼 마감일 없이 늘 이용하는 분류는 그 분류의 공지를 검색해서 보여준다.
            results = search_campus_benefits("이용 가능한 혜택", args["category"])
    else:
        results = search_campus_benefits(args["question"])
        if args["category"]:
            # 모델이 분류를 잘못 골라도 정답을 놓치지 않게, 전체 검색에 분류 검색을 더한다.
            results += search_campus_benefits(args["question"], args["category"])

    items = []
    added_ids = []
    for result in results:
        card = result["card"]
        if card.id in added_ids:  # 두 검색에 모두 나온 공지는 한 번만 넣는다
            continue
        added_ids.append(card.id)
        found[card.id] = result
        item = card.model_dump(mode="json")  # 날짜를 글자로 바꾼 딕셔너리
        item["d_day"] = result["d_day"]
        item["sejong_check_required"] = result["sejong_check_required"]
        items.append(item)
    return json.dumps(items, ensure_ascii=False)


# ─────────────────────────────────────────────
# 2. 모델에게 묻기
# ─────────────────────────────────────────────
def ask_model(message, previous_response_id, found, collected):
    """도구 호출이 끝날 때까지 모델과 주고받는다. (마지막 응답, 사용한 도구 이름)을 돌려준다."""
    client = OpenAI(api_key=OPENAI_API_KEY, timeout=30, max_retries=1)
    next_input = [{"role": "user", "content": message}]
    called_tools = []

    for round_number in range(MAX_TOOL_ROUNDS + 1):
        # parse: create와 같지만 답변을 text_format에 정한 양식으로 받는다.
        response = client.responses.parse(
            model=OPENAI_MODEL,
            reasoning={"effort": REASONING_EFFORT},
            instructions=make_instructions(),
            input=next_input,
            previous_response_id=previous_response_id,  # 앞의 대화에 이어서 묻는다
            tools=TOOLS,
            # 마지막 차례에는 도구를 못 쓰게 해서 반드시 답변을 받는다.
            tool_choice="none" if round_number == MAX_TOOL_ROUNDS else "auto",
            text_format=ModelAnswer,
        )

        # 도구 실행 결과를 모아 다음 차례에 보낸다.
        next_input = []
        for item in response.output:
            if item.type == "function_call":
                next_input.append(
                    {
                        "type": "function_call_output",
                        "call_id": item.call_id,
                        "output": run_tool(item.name, item.arguments, found, collected),
                    }
                )
                if item.name not in called_tools:
                    called_tools.append(item.name)
        if not next_input:  # 도구를 부르지 않았으면 답변이 완성된 것이다
            break
        previous_response_id = response.id

    if response.output_parsed is None:  # 모델이 답변을 거부한 경우
        raise ValueError("모델이 양식에 맞는 답변을 주지 않았습니다.")
    return response, called_tools


# ─────────────────────────────────────────────
# 3. 로그 저장
# ─────────────────────────────────────────────
def save_log(question, result, response_ms):
    """질문과 답변을 chat_logs에 저장한다. 저장에 실패해도 답변은 그대로 보낸다."""
    try:
        with connect() as conn:
            conn.execute(
                """INSERT INTO chat_logs
                   (session_id, response_id, question, answer, called_tools, response_ms)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (
                    result.session_id,
                    result.response_id,
                    question,
                    result.answer,
                    result.called_tools,
                    response_ms,
                ),
            )
    except Exception as e:
        print(f"[로그 저장 실패] {type(e).__name__}: {e}")


# ─────────────────────────────────────────────
# 4. 전체 흐름
# ─────────────────────────────────────────────
def ask_certificate_name(message, session_id, session, department):
    """어떤 자격증인지 되묻는다. 다음 답에서 쓸 수 있게 학생이 물은 말을 기억한다."""
    sessions[session_id] = {**session, "asked": message}
    topic = ASK_NAME_FIRST[message]
    return ChatResponse(
        session_id=session_id,
        response_id=session["response_id"] or "",
        answer=ASK_NAME,
        quick_actions=[
            QuickAction(label=name, prompt=f"{name} {topic} 알려줘")
            for name in choose_certificates(department, topic)
        ],
    )


def find_upcoming(topic):
    """질문의 주제와 맞는, 곧 다시 열릴 수 있는 혜택을 예상 시기 순서로 찾는다.

    공지까지 모델이 고르게 했더니 같은 질문에도 나올 때와 안 나올 때가 있어서 Python이 고른다.
    """
    if topic == "없음":
        return []
    picked = []
    for result in list_upcoming_benefits():
        card = result["card"]
        if topic == "장학":
            matched = card.category == "교내_장학"
        else:
            matched = any(word in card.title + card.benefit for word in TOPIC_WORDS[topic])
        if matched:
            picked.append(UpcomingBenefit(card=card, expected_month=result["expected"].month))
    return picked


def chat(message, session_id=None, department=None):
    """질문 하나에 답한다."""
    start = time.time()

    # 처음 온 질문이거나 모르는 대화 번호면 새 대화를 시작한다.
    if session_id not in sessions:
        session_id = str(uuid.uuid4())
    session = sessions.get(session_id, {"response_id": None, "found": {}})
    found = dict(session["found"])  # 앞에서 찾은 공지도 이어서 쓸 수 있게 복사한다

    if message in ASK_NAME_FIRST:
        result = ask_certificate_name(message, session_id, session, department)
        save_log(message, result, round((time.time() - start) * 1000))
        return result

    # 바로 앞에서 되물었으면, "전기기사"처럼 이름만 답해도 알아듣게 앞의 대화를 붙여 보낸다.
    question = message
    if "asked" in session:
        question = f'(학생이 "{session["asked"]}"라고 물어서 홍이가 "{ASK_NAME}"라고 되물었다.)\n학생의 답: {message}'

    collected = {
        "exams": [],
        "hrdk_sources": [],
        "web_sources": [],
        "cost_cards": [],
    }
    response, called_tools = ask_model(question, session["response_id"], found, collected)
    model_answer = response.output_parsed
    sessions[session_id] = {"response_id": response.id, "found": found}

    # 모델이 고른 공지로 카드를 만든다. 검색한 적 없는 id와 중복은 버린다.
    benefit_ids = []
    for benefit_id in model_answer.benefit_ids:
        if benefit_id in found and benefit_id not in benefit_ids:
            benefit_ids.append(benefit_id)
    if "list_open_benefits" in called_tools:
        # 신청 가능한 목록은 마감이 가까운 순서로 보여준다. 마감일이 없는 공지는 뒤로 보낸다.
        with_deadline = [i for i in benefit_ids if found[i]["d_day"] is not None]
        without_deadline = [i for i in benefit_ids if found[i]["d_day"] is None]
        with_deadline.sort(key=lambda i: found[i]["d_day"])
        benefit_ids = with_deadline + without_deadline
    cards = [found[benefit_id]["card"] for benefit_id in benefit_ids]

    # 곧 열릴 수 있는 혜택. 위 카드에 나온 공지는 뺀다.
    upcoming_benefits = [
        item
        for item in find_upcoming(model_answer.upcoming_topic)
        if item.card.id not in benefit_ids
    ]

    dday_badges = []
    for card in cards:
        d_day = found[card.id]["d_day"]
        if d_day is not None:
            dday_badges.append(DdayBadge(benefit_id=card.id, deadline=card.deadline, d_day=d_day))

    try:
        cost_cards, exam_cards, hrdk_sources = make_hrdk_cards(collected["exams"])
    except Exception as e:  # HRDK 응답 형식이 바뀌어도 설명은 보낸다
        print(f"[HRDK 카드 만들기 실패] {type(e).__name__}: {e}")
        cost_cards, exam_cards, hrdk_sources = [], [], []
    school_sources = [make_source("school_rag", card.title, card.source_url) for card in cards]

    # 웹 검색 답변에 가끔 섞이는 출처 기호를 지운다. 출처는 카드 아래에 링크로 따로 보여 준다.
    answer = re.sub(r"\s*\ue200.*?\ue201", "", model_answer.answer)

    # 모델이 세종 확인 문구를 빠뜨리면 여기서 붙인다.
    check_titles = [card.title for card in cards if found[card.id]["sejong_check_required"]]
    if check_titles and SEJONG_NOTICE not in answer:
        answer += f"\n\n**{', '.join(check_titles)}**: {SEJONG_NOTICE}"

    result = ChatResponse(
        session_id=session_id,
        response_id=response.id,
        answer=answer,
        benefit_cards=cards,
        upcoming_benefits=upcoming_benefits,
        cost_cards=cost_cards + collected["cost_cards"],
        exam_cards=exam_cards,
        dday_badges=dday_badges,
        sources=school_sources + collected["hrdk_sources"] + hrdk_sources + collected["web_sources"],
        quick_actions=model_answer.quick_actions,
        called_tools=called_tools,
    )
    save_log(message, result, round((time.time() - start) * 1000))
    return result
