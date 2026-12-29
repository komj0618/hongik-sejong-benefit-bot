"""공식 사이트 웹 검색. 학교 공지와 HRDK에 없는 정보를 찾는다."""

import re
from datetime import date

from openai import OpenAI

from app.config import OPENAI_API_KEY, OPENAI_MODEL
from app.schemas import make_source

# 이 사이트들(하위 주소 포함)에서만 찾는다. go.kr은 모든 정부 사이트다.
OFFICIAL_SITES = [
    "go.kr", "korea.kr", "hongik.ac.kr", "q-net.or.kr", "hrdkorea.or.kr", "worldjob.or.kr",
    "korcham.net", "dataq.or.kr", "toeic.co.kr", "opic.or.kr", "ets.org",
]  # fmt: skip

# 자주 묻는 시험의 정식 응시료. 2026-12-29에 시행기관 공지에서 직접 확인했다.
# 토익 공지는 이미지라서 웹 검색으로는 금액을 읽지 못한다. 요금이 바뀌면 고쳐야 한다.
KNOWN_FEES = [
    {
        "words": ["토익", "TOEIC"],
        "not_words": ["스피킹", "SPEAKING", "라이팅", "WRITING"],  # 요금이 다른 시험
        "text": "토익(TOEIC) 정기시험 응시료는 52,500원이다. (2024년 6월 16일 시험부터 적용)",
        "title": "토익 응시료 공지",
        "url": "https://exam.toeic.co.kr/news/noticeView.php?noticeCode=9826",
    },
    {
        "words": ["컴퓨터활용능력", "컴활"],
        "not_words": [],
        "text": "컴퓨터활용능력 1급과 2급의 응시료는 필기 20,500원, 실기 25,000원이다. "
        "(2024년 3월 1일 시험부터 적용)",
        "title": "대한상공회의소 응시료 공지",
        "url": "https://license.korcham.net/customer/noticeview.do?num=227746",
    },
    {
        "words": ["워드프로세서"],
        "not_words": [],
        "text": "워드프로세서 응시료는 필기 19,000원, 실기 22,000원이다. (2024년 3월 1일 시험부터 적용)",
        "title": "대한상공회의소 응시료 공지",
        "url": "https://license.korcham.net/customer/noticeview.do?num=227746",
    },
]

SEARCH_RULES = """
오늘은 {today}이다. 공식 사이트에서 찾은 내용만 한국어로 5문장 이내로 정리한다.
금액은 "20,500원"처럼 쓰고, 지금 적용되는 최신 금액만 쓴다. 근거 자료의 날짜를 알면 함께 적는다.
지금 적용되는 금액인지 확인하지 못했으면 금액을 쓰지 말고 찾지 못했다고 쓴다.
"""

# 같은 검색은 그날 하루 동안 저장한 결과를 다시 쓴다.
cache = {}


def find_known_fee(query):
    """응시료를 묻는 검색이면 미리 확인해 둔 금액을 찾는다. 없으면 None이다."""
    query = query.upper()
    if "응시료" not in query:
        return None
    for fee in KNOWN_FEES:
        has_word = any(word in query for word in fee["words"])
        has_other = any(word in query for word in fee["not_words"])
        if has_word and not has_other:
            source = make_source("official_site", fee["title"], fee["url"])
            return {"text": fee["text"], "sources": [source]}
    return None


def search_web(query):
    """웹을 검색해 {"text": 정리한 글, "sources": 출처 목록}을 돌려준다."""
    key = (date.today(), query)
    if key in cache:
        return cache[key]

    known = find_known_fee(query)
    if known:
        cache[key] = known
        return known

    client = OpenAI(api_key=OPENAI_API_KEY, timeout=20, max_retries=0)
    response = client.responses.create(
        model=OPENAI_MODEL,
        reasoning={"effort": "low"},
        instructions=SEARCH_RULES.format(today=date.today()),
        input=query,
        tools=[{"type": "web_search", "filters": {"allowed_domains": OFFICIAL_SITES}}],
    )

    sources = {}  # 같은 주소는 한 번만 넣는다
    for item in response.output:
        if item.type != "message":
            continue
        for part in item.content:
            for citation in getattr(part, "annotations", []):
                if citation.type == "url_citation":
                    url = re.sub(r"[?&]utm_source=openai", "", citation.url)
                    title = " ".join((citation.title or "공식 사이트").split())[:40]
                    sources[url] = make_source("web_search", title, url)

    text = response.output_text
    if not sources:  # 출처가 없는 내용은 쓰지 않는다
        text = "공식 사이트에서 찾지 못했습니다."
    result = {"text": text, "sources": list(sources.values())}
    cache[key] = result
    return result


def is_found_amount(amount):
    """오늘 찾은 글에 이 금액이 있는지 확인한다."""
    for (day, _), result in cache.items():
        # 앞에 다른 숫자가 붙은 금액(예: 120,500원)과 헷갈리지 않게 한다.
        if day == date.today() and re.search(rf"(?<![\d,]){amount:,}원", result["text"]):
            return True
    return False
