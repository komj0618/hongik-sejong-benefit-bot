"""HRDK MCP 서버에서 자격증 정보를 조회하고, 응시료·시험 일정 카드와 출처를 만든다.

금액과 날짜는 모델이 쓴 글이 아니라 HRDK 응답에서 직접 꺼낸다.
"""

import json
import re
import urllib.request
from datetime import date

from app.mcp_config import HRDK_QUAL_URL
from app.schemas import DateRange, ExamCard, ExamRound, make_cost_card, make_source

QNET_URL = "https://www.q-net.or.kr"

# 청년 국가기술자격 응시료 지원 (2026년 큐넷 공지로 확인). 해가 바뀌면 다시 확인해야 한다.
YOUTH_SUPPORT_YEAR = 2026
YOUTH_SUPPORT_RATE = 50  # 퍼센트
YOUTH_SUPPORT_CONDITION = "만 34세 이하(1991년 이후 출생) · 연 3회까지 · 예산 소진 시 종료 · 2026년 기준"
YOUTH_SUPPORT_URL = (
    "https://q-net.or.kr/man004.do?ARTL_SEQ=5251124&BOARD_ID=Q001&gId=&gSite=Q&id=man00402"
)
TECHNICAL_GRADES = ["기사", "기능사", "기술사", "기능장"]  # 국가기술자격. 전문자격은 대상이 아니다

# 거의 매주 치르는 상시시험. HRDK 일정표만으로는 구분할 수 없어 직접 적었다.
ALWAYS_EXAMS = [
    "한식조리기능사", "양식조리기능사", "중식조리기능사", "일식조리기능사",
    "제과기능사", "제빵기능사", "지게차운전기능사", "굴착기운전기능사",
    "미용사(일반)", "미용사(피부)", "미용사(네일)", "미용사(메이크업)",
]  # fmt: skip

# 조회할 항목 → HRDK 도구 이름
HRDK_TOOLS = {
    "fee": "get_exam_fee",
    "schedule": "get_exam_schedule",
    "pass_rate": "get_pass_rate",
}

MAX_KEYWORDS = 2  # 자격증을 찾을 때 한 번에 쓸 검색어 수. 1분에 30번 제한 때문에 적게 둔다

# 한 번 조회한 결과는 그날 하루 동안 다시 쓴다. HRDK는 1분에 30번까지만 요청할 수 있다.
cache = {}


# ─────────────────────────────────────────────
# 1. 조회
# ─────────────────────────────────────────────
def call_hrdk(tool_name, arguments):
    """HRDK MCP 서버의 도구를 실행하고 결과 글을 돌려준다."""
    key = (date.today(), tool_name, str(arguments))
    if key in cache:
        return cache[key]

    # MCP는 정해진 형식(JSON-RPC)으로 도구 이름과 인자를 보낸다.
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool_name, "arguments": arguments},
    }
    request = urllib.request.Request(
        HRDK_QUAL_URL,
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
        },
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        reply = response.read().decode()

    # 응답은 "data: {...}" 줄에 담겨 온다.
    for line in reply.splitlines():
        if line.startswith("data: "):
            result = json.loads(line[6:])["result"]
            text = result["content"][0]["text"]
            if result.get("isError"):  # 오류 문구를 정상 결과로 저장하지 않는다
                raise ValueError(text[:200])
            cache[key] = text
            return text
    raise ValueError("HRDK 응답에 내용이 없습니다.")


def get_exam_info(exam_name, items):
    """시험 하나의 응시료, 일정, 합격률 중 필요한 것을 조회한다. 예: {"fee": "# 정보처리기사 ..."}"""
    results = {}
    for item in items:
        arguments = {"qualificationName": exam_name}
        if item == "schedule":
            arguments["year"] = date.today().year
        try:
            text = call_hrdk(HRDK_TOOLS[item], arguments)
            if item == "schedule":
                text = hide_unsure_dates(text)
            if item == "fee":
                text += describe_costs(make_fee_cards(text))
            results[item] = text
        except Exception as e:
            print(f"[HRDK 조회 실패] {type(e).__name__}: {e}")
            results[item] = "HRDK 서버에 연결하지 못했습니다."
    return results


def search_certificates(keywords):
    """이름이나 직무 분야에 검색어가 들어간 국가자격증을 찾는다. 예: ["정보통신"]

    찾은 자격증이 없으면 빈 목록, HRDK에 연결하지 못했으면 None을 돌려준다.
    """
    certificates = {}  # 여러 검색어에 함께 나온 자격증은 한 번만 넣는다
    for keyword in keywords[:MAX_KEYWORDS]:
        try:
            text = call_hrdk("search_qualification", {"query": keyword, "limit": 50})
        except Exception as e:
            print(f"[HRDK 자격증 검색 실패] {type(e).__name__}: {e}")
            # 서버가 멈췄으면 남은 검색어도 오래 걸리므로 지금까지 찾은 것만 쓴다.
            return list(certificates.values()) or None
        for line in text.splitlines():
            cells = [cell.strip() for cell in line.strip("| ").split("|")]
            # 표의 줄: 종목코드 | 종목명 | 계열 | 직무분야
            if len(cells) == 4 and re.fullmatch(r"\w{4}", cells[0]) and cells[0] != "종목코드":
                certificates[cells[1]] = {"name": cells[1], "field": cells[3]}
    return list(certificates.values())


def describe_costs(cards):
    """Python이 계산한 실부담액을 모델에게 알려줄 글로 만든다."""
    text = ""
    for card in cards:
        if card.government_support:
            text += f"\n- {card.item_name}: 청년 지원 {card.government_support:,}원을 받으면 "
            text += f"예상 실부담액 {card.out_of_pocket:,}원 (조건: {card.condition})"
    return text


def hide_unsure_dates(text):
    """날짜가 확실하지 않은 일정표는 모델에게도 보여주지 않는다."""
    card = make_exam_card(text)
    if card is None or card.schedule_status == "confirmed":
        return text
    reason = "거의 매주 치르는 상시시험" if card.schedule_status == "always" else "일정 확인 필요"
    return f"{text.splitlines()[0]}\n{reason}. 날짜는 큐넷에서 확인해야 합니다."


# ─────────────────────────────────────────────
# 2. 응답 읽기
# ─────────────────────────────────────────────
def read_title(text):
    """첫 줄에서 (시험 이름, 등급)을 읽는다. 예: "# 정보처리기사 (종목코드 1320 · 기사 · 정보통신)" """
    match = re.match(r"# (.+?) \(종목코드 \w+ · ([^·)]+)", text)
    if match is None:  # 종목을 찾지 못한 응답
        return None, None
    return match.group(1), match.group(2).strip()


# ─────────────────────────────────────────────
# 3. 카드 만들기
# ─────────────────────────────────────────────
def make_fee_cards(text):
    """응시료 응답("1차 : 19400, 2차 : 22600")을 단계별 카드로 만든다."""
    name, grade = read_title(text)
    if name is None:
        return []
    cards = []
    for step, fee in re.findall(r"(\d차) : (\d+)", text):
        if grade in ("기사", "기능사"):  # 산업기사도 HRDK에서는 "기사"로 나온다
            step = {"1차": "필기", "2차": "실기"}.get(step, step)
        support = None
        condition = ""
        if grade in TECHNICAL_GRADES and date.today().year == YOUTH_SUPPORT_YEAR:
            support = int(fee) * YOUTH_SUPPORT_RATE // 100
            condition = YOUTH_SUPPORT_CONDITION
        cards.append(
            make_cost_card(
                f"{name} {step}", int(fee), government_support=support, condition=condition
            )
        )
    return cards


def read_dates(cell):
    """표의 한 칸에서 (시작일, 종료일)을 읽는다. 날짜가 하루면 둘이 같고, 없으면 None이다."""
    dates = [date.fromisoformat(d) for d in re.findall(r"\d{4}-\d{2}-\d{2}", cell)]
    if not dates:
        return None, None
    return dates[0], dates[-1]


def read_rounds(text, today):
    """일정표를 읽어 회차·단계별로 정리한다. 같은 회차의 추가 접수 기간은 하나로 합친다."""
    year = re.search(r"(\d{4})년 시험일정", text).group(1)
    rounds = {}
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 7 or not cells[0].isdigit():  # 표의 제목 줄은 건너뛴다
            continue
        # 앞의 세 칸은 필기, 뒤의 세 칸은 실기의 접수·시험·발표
        for stage, (apply, exam, result) in [("필기", cells[1:4]), ("실기", cells[4:7])]:
            exam_start, exam_end = read_dates(exam)
            apply_start, apply_end = read_dates(apply)
            if exam_start is None or apply_start is None:
                continue
            key = (int(cells[0]), stage)
            if key not in rounds:
                rounds[key] = ExamRound(
                    round=f"{year}년 {cells[0]}회",
                    stage=stage,
                    exam_start=exam_start,
                    exam_end=exam_end,
                    result_date=read_dates(result)[0],
                )
            period = DateRange(start=apply_start, end=apply_end)
            if period not in rounds[key].registration_periods:
                rounds[key].registration_periods.append(period)

    for item in rounds.values():
        item.registration_periods.sort(key=lambda period: period.start)
        for period in item.registration_periods:  # 아직 끝나지 않은 가장 빠른 접수 기간
            if period.end >= today:
                item.d_day = (period.end - today).days
                break
    return sorted(rounds.values(), key=lambda item: item.exam_start)


def make_exam_card(text, today=None):
    """일정 응답을 카드로 만든다. 이 종목의 일정이 확실할 때만 날짜를 담는다."""
    today = today or date.today()
    name, grade = read_title(text)
    if name is None:
        return None
    if name in ALWAYS_EXAMS:
        return ExamCard(name=name, schedule_status="always", source_url=QNET_URL)

    # 기능사와 전문자격은 다른 종목의 회차가 섞여 나와서 날짜를 보여주지 않는다.
    rounds = read_rounds(text, today) if grade == "기사" else []
    # 기사 시험은 1년에 3~4회다. 번호가 더 크면 다른 시험의 일정이 섞인 것이다.
    if not rounds or any(int(r.round.split()[1][:-1]) > 4 for r in rounds):
        return ExamCard(name=name, schedule_status="check_required", source_url=QNET_URL)

    # 아직 끝나지 않은 일정만, 모두 끝났으면 참고용으로 마지막 회차를 보여준다.
    remaining = [r for r in rounds if r.exam_end >= today]
    if not remaining:
        remaining = [r for r in rounds if r.round == rounds[-1].round]
    return ExamCard(name=name, schedule_status="confirmed", rounds=remaining, source_url=QNET_URL)


def make_hrdk_cards(exam_results):
    """이번 답변에서 조회한 결과들로 (응시료 카드, 일정 카드, 출처)를 만든다."""
    cost_cards = {}  # 같은 시험을 두 번 조회해도 카드는 하나만 만든다
    exam_cards = {}
    sources = {}
    for results in exam_results:
        for item, text in results.items():
            name, _ = read_title(text)
            if name is None:  # 종목을 찾지 못했거나 연결하지 못한 결과
                continue
            sources[name] = make_source("hrdk_official", f"{name} 시험 정보", QNET_URL)
            if item == "fee":
                for card in make_fee_cards(text):
                    cost_cards[card.item_name] = card
                    if card.government_support:
                        sources["청년 지원"] = make_source(
                            "hrdk_official", "청년 국가기술자격 응시료 지원", YOUTH_SUPPORT_URL
                        )
            if item == "schedule":
                exam_cards[name] = make_exam_card(text)
    return list(cost_cards.values()), list(exam_cards.values()), list(sources.values())
