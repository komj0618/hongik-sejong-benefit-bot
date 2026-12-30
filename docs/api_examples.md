# `/api/chat` 응답 예시 (프론트엔드용)

화면을 만들 때 가짜 데이터로 쓰는 예시입니다. 형식의 기준은 [`app/schemas.py`](../app/schemas.py)입니다.

- `/api/chat`에서 교내 혜택 검색, 이어지는 질문, 출처, D-Day가 동작합니다. `cost_cards`, `exam_cards`, `chart_image`는 아직 비어 있습니다.
- 서버 실행: `uvicorn app.main:app --reload` → http://127.0.0.1:8000
- `answer`, `quick_actions`, `session_id`, `response_id`는 직접 쓴 예시 값입니다. 실제 문구는 매번 달라집니다.
- D-Day는 2026-12-28 기준입니다.

## 요청

`POST /api/chat`

```json
{
  "session_id": null,
  "message": "토익 응시료 지원받을 수 있어?"
}
```

- 첫 질문은 `session_id`를 `null`로 보냅니다.
- 다음 질문부터는 응답으로 받은 `session_id`를 그대로 보냅니다. 그래야 앞의 대화가 이어집니다.
- 서버를 다시 시작하면 이전 대화를 잊습니다. 이때는 새 `session_id`가 오므로 항상 마지막으로 받은 값을 저장하세요.
- `department`는 넣지 않아도 됩니다. 내 정보에서 고른 학과를 보내면 자격증 버튼이 전공에 맞게 나옵니다.
- `message`는 1~1,000자입니다. 빈칸만 있으면 보내지 않게 막아 주세요.

## 꼭 지킬 것

1. 목록(`benefit_cards` 등)은 비어 있으면 `[]`입니다. 비어 있는 영역은 화면에서 숨깁니다.
2. D-Day는 `dday_badges`에 있는 값만 표시합니다. 화면에서 직접 계산하지 않습니다.
3. D-Day 배지가 없는 카드에는 원문 링크(`source_url`)를 눈에 띄게 보여줍니다.
4. `세종 지원 가능 여부 원문 확인 필요` 문구는 지우거나 줄이지 않습니다.
5. 공지 링크는 대부분 개별 공지로 연결됩니다. 다만 주소가 `/notice-undergrad.do`로 끝나면 **공지 목록 페이지**입니다. 이때 버튼 문구는 "공지 목록에서 확인"처럼 쓰고 제목을 함께 보여 주세요.
6. `answer`에는 `**굵게**`, `- 목록`, 줄바꿈 같은 마크다운이 들어올 수 있습니다. HTML로 바꿀 때는 태그가 그대로 실행되지 않게 처리해 주세요.

---

## 예시 1. 신청 가능한 혜택

질문: "토익 응시료 지원받을 수 있어?" → 혜택 카드, D-Day, 출처, 버튼

```json
{
  "session_id": "demo-session",
  "response_id": "resp_example_1",
  "answer": "**2026 어학인증시험 응시장학금**을 신청할 수 있어요.\n\n- TOEIC 700점 2만원, 800점 3만원, 900점 4만원\n- 신청 마감은 2027년 1월 25일이고, 예산이 소진되면 일찍 끝날 수 있어요.",
  "benefit_cards": [
    {
      "id": "in_2026_022",
      "category": "교내_장학",
      "title": "2026 어학인증시험 응시장학금",
      "deadline": "2027-01-25",
      "status": "open",
      "target": "세종 재학생, 시험일 기준4학기 이수(편입 포함), 직전15학점·경고 없음, 초과학기10학점·전액납부, 서울·휴학·졸업유예·대학원 제외",
      "benefit": "동일 시험 학기당2회. TOEIC/JPT 700/800/900점 2/3/4만원, 토스·OPIc IM1/IM2/IH 3/5/7만원, TOEFL79/92점 12/14만원, IELTS6/6.5 12/14만원, HSK5급180/200·6급180 4/8/9만원, DELF/DALF·Goethe B1/B2 12/14만원, KBS 2-/2+/1급 2/2.5/3만원, TOKL3/2/1급 2/2.5/3만원",
      "how_to_apply": "HI-UP 비교과 어학인증 검색, 정식 성적표 PDF/이미지와 클래스넷 계좌 등록",
      "note": "2026년 시험 대상. 차수3/1~4/25, 4/26~7/25, 9/1~10/25, 10/26~2027/1/25. 지급5·8·11·2월, 예산 소진 조기종료, 중복수혜 등록금 초과 가능. 044-860-2635. 공지 목록 번호: 973.",
      "source_url": "https://inno.hongik.ac.kr/career/boardview/1/907",
      "updated_at": "2026-12-23"
    }
  ],
  "cost_cards": [],
  "exam_cards": [],
  "dday_badges": [
    {
      "benefit_id": "in_2026_022",
      "deadline": "2027-01-25",
      "d_day": 28
    }
  ],
  "sources": [
    {
      "type": "school_rag",
      "title": "2026 어학인증시험 응시장학금",
      "url": "https://inno.hongik.ac.kr/career/boardview/1/907",
      "label": "[학교 공지 RAG]"
    }
  ],
  "quick_actions": [
    {
      "label": "800점이면 얼마야?",
      "prompt": "토익 800점이면 얼마 받을 수 있어?"
    },
    {
      "label": "신청 방법 알려줘",
      "prompt": "어학인증시험 응시장학금 신청 방법 알려줘"
    }
  ],
  "called_tools": [
    "search_campus_benefits"
  ],
  "chart_image": null
}
```

## 예시 2. 마감된 혜택

질문: "기숙사 신청하고 싶어" → 카드를 흐리게 하고 "마감" 표시, D-Day 배지 없음

```json
{
  "session_id": "demo-session",
  "response_id": "resp_example_2",
  "answer": "지금 신청할 수 있는 기숙사 모집은 없어요. **2026-2학기 모집은 모두 마감**됐습니다. 다음 모집 일정은 원문 공지에서 확인해 주세요.",
  "benefit_cards": [
    {
      "id": "in_2026_043",
      "category": "교내_복지",
      "title": "2026-2 세종 기숙사 정기모집",
      "deadline": "2026-07-12",
      "status": "closed",
      "target": "세종 학부·대학원·외국인·복학 예정자, 성적경고·벌점15점 이상·휴학·초과학기 등 제외",
      "benefit": "기숙사 입사, 취약계층 증빙 우대 가능",
      "how_to_apply": "https://sdorm.hongik.ac.kr 1차7/6~12, 외국인7/20~22, 복학8/3~5, 추가8/19~20",
      "note": "결과7/15·7/24·8/7·8/21, 입사8/30~31, 룸메이트8/25 13시~8/26 정오, 서류·보호자 연락처. 공지 목록 번호: 819.",
      "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=153512&noCat=32",
      "updated_at": "2026-12-23"
    },
    {
      "id": "in_2026_038",
      "category": "교내_복지",
      "title": "2026-2 세종 기숙사 추가모집",
      "deadline": "2026-08-20",
      "status": "closed",
      "target": "세종 재학생, 최근1년 성적경고·벌점15점 이상·질병 부적합·미납·휴학·제적·초과학기·수료/연구 제외, 최대8학기(건축10)",
      "benefit": "두루암88명·새로암348명 총436명, 기숙사 입사 기회",
      "how_to_apply": "8/19 9:30~8/20 12시 https://sdorm.hongik.ac.kr 1지망 선착순",
      "note": "8/21 13시 결과, 8/22 9:30~8/23 15시 납부, 통금0~5시, 결핵검사3개월 이내, 외국인 홍역2회, 서류·계좌·보호자 연락처. 044-860-2320/2712. 공지 목록 번호: 887.",
      "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=155250&noCat=32",
      "updated_at": "2026-12-23"
    }
  ],
  "cost_cards": [],
  "exam_cards": [],
  "dday_badges": [],
  "sources": [
    {
      "type": "school_rag",
      "title": "2026-2 세종 기숙사 정기모집",
      "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=153512&noCat=32",
      "label": "[학교 공지 RAG]"
    },
    {
      "type": "school_rag",
      "title": "2026-2 세종 기숙사 추가모집",
      "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=155250&noCat=32",
      "label": "[학교 공지 RAG]"
    }
  ],
  "quick_actions": [
    {
      "label": "지난 모집 조건 보기",
      "prompt": "2026-2 기숙사 정기모집 대상과 조건 알려줘"
    },
    {
      "label": "다른 복지 혜택",
      "prompt": "신청 가능한 교내 복지 혜택 알려줘"
    }
  ],
  "called_tools": [
    "search_campus_benefits"
  ],
  "chart_image": null
}
```

## 예시 3. 상시 모집과 원문 확인 필요

두 공지를 한 화면에서 확인하려고 합친 예시입니다. → D-Day 대신 "상시", "원문 확인 필요"와 원문 링크 표시

```json
{
  "session_id": "demo-session",
  "response_id": "resp_example_3",
  "answer": "두 가지를 찾았어요.\n\n- **영자신문사 Tidings 신입기자**: 상시 모집이에요. 세종 지원 가능 여부 원문 확인 필요\n- **동계방학 전산실습실**: 별도 신청 없이 정해진 시간에 이용할 수 있어요.",
  "benefit_cards": [
    {
      "id": "in_2026_009",
      "category": "교내_장학",
      "title": "홍익대학교 영자신문사 Tidings 신입기자 모집",
      "deadline": "상시",
      "status": "always",
      "target": "2026-2 재학생, 연속4학기 이상 활동 가능, 휴학생 제외. 세종 지원 가능 여부 원문 확인 필요",
      "benefit": "취재비·장학금·원고료, 봉사시간(본문10시간/포스터15시간 상충)",
      "how_to_apply": "응시원서 작성 후 htidings@gmail.com 또는 서울 Z2 이천득관101 방문, 필기·면접",
      "note": "연4회 잡지 발간, 학기 주1회, 방학 주2회 기초훈련. 포스터 이메일과 본문 상이, 본문 우선. 02-320-1341. 공지 목록 번호: 1043.",
      "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161072&noCat=514",
      "updated_at": "2026-12-23"
    },
    {
      "id": "in_2026_006",
      "category": "교내_복지",
      "title": "세종 동계방학 전산실습실 및 자유이용실 안내",
      "deadline": "원문 확인 필요",
      "status": "check_required",
      "target": "세종캠퍼스 학생",
      "benefit": "가온관 A304 CAD, A306 자유이용실, A307 PC 이용. 가온3층·새움2층 출력, 공학2관 지하1층·학생회관2층 PC 키오스크",
      "how_to_apply": "별도 신청 없이 정해진 시간 이용",
      "note": "12/21~2027/2/26 평일10~16시, 12/21~23 및 2/22~26 9~17시, 주말·공휴일·12/24·1/8·1/15 휴무, 상경관 E204/E508-2 폐쇄. 공지 목록 번호: 1060.",
      "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161476&noCat=32",
      "updated_at": "2026-12-23"
    }
  ],
  "cost_cards": [],
  "exam_cards": [],
  "dday_badges": [],
  "sources": [
    {
      "type": "school_rag",
      "title": "홍익대학교 영자신문사 Tidings 신입기자 모집",
      "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161072&noCat=514",
      "label": "[학교 공지 RAG]"
    },
    {
      "type": "school_rag",
      "title": "세종 동계방학 전산실습실 및 자유이용실 안내",
      "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161476&noCat=32",
      "label": "[학교 공지 RAG]"
    }
  ],
  "quick_actions": [
    {
      "label": "전산실 이용 시간",
      "prompt": "동계방학 전산실습실 이용 시간 알려줘"
    }
  ],
  "called_tools": [
    "search_campus_benefits"
  ],
  "chart_image": null
}
```

## 예시 4. 자격증 응시료와 시험 일정

질문: "정보처리기사 응시료랑 일정 알려줘" → 응시료 카드, 시험 일정 카드

> 응시료와 일정은 HRDK에서 조회한 값입니다. 일정은 아직 끝나지 않은 회차만 보내고, 모두 끝났으면 마지막 회차를 보냅니다. 국가기술자격은 청년 지원 50%를 `government_support`에 넣고, 조건을 `condition`에 적습니다. 예시의 `null`은 지원을 확인하지 못한 경우입니다.

```json
{
  "session_id": "demo-session",
  "response_id": "resp_example_4",
  "answer": "정보처리기사 응시료는 필기 19,400원, 실기 22,600원이에요. 2026년 시험은 모두 끝났고, 2027년 일정은 큐넷에서 확인해 주세요.",
  "benefit_cards": [],
  "cost_cards": [
    {
      "item_name": "정보처리기사 필기",
      "official_fee": 19400,
      "school_support": null,
      "government_support": null,
      "condition": "",
      "out_of_pocket": 19400,
      "saved_amount": 0
    },
    {
      "item_name": "정보처리기사 실기",
      "official_fee": 22600,
      "school_support": null,
      "government_support": null,
      "condition": "",
      "out_of_pocket": 22600,
      "saved_amount": 0
    }
  ],
  "exam_cards": [
    {
      "name": "정보처리기사",
      "schedule_status": "confirmed",
      "rounds": [
        {
          "round": "2026년 3회",
          "stage": "필기",
          "registration_periods": [
            {
              "start": "2026-07-20",
              "end": "2026-07-23"
            },
            {
              "start": "2026-08-01",
              "end": "2026-08-02"
            }
          ],
          "exam_start": "2026-08-07",
          "exam_end": "2026-09-01",
          "result_date": "2026-09-09",
          "d_day": null
        },
        {
          "round": "2026년 3회",
          "stage": "실기",
          "registration_periods": [
            {
              "start": "2026-09-21",
              "end": "2026-10-19"
            }
          ],
          "exam_start": "2026-10-24",
          "exam_end": "2026-11-15",
          "result_date": "2026-12-11",
          "d_day": null
        }
      ],
      "source_url": "https://www.q-net.or.kr"
    }
  ],
  "dday_badges": [],
  "sources": [
    {
      "type": "hrdk_official",
      "title": "정보처리기사 시험 정보",
      "url": "https://www.q-net.or.kr",
      "label": "[HRDK 공식]"
    }
  ],
  "quick_actions": [
    {
      "label": "합격률 알려줘",
      "prompt": "정보처리기사 합격률 알려줘"
    }
  ],
  "called_tools": [
    "get_exam_info"
  ],
  "chart_image": null
}
```

**지원금이 있는 응시료 카드** (금액은 설명용이며 실제 시험이 아닙니다)

```json
{
  "item_name": "예시 시험",
  "official_fee": 50000,
  "school_support": 30000,
  "government_support": 0,
  "condition": "800점 이상 취득 시",
  "out_of_pocket": 20000,
  "saved_amount": 30000
}
```

**상시시험이라 날짜가 없는 일정 카드**

```json
{
  "name": "한식조리기능사",
  "schedule_status": "always",
  "rounds": [],
  "source_url": "https://www.q-net.or.kr"
}
```

## 예시 5. 결과 없음

카드가 모두 비어 있습니다. → 답변과 버튼만 표시

```json
{
  "session_id": "demo-session",
  "response_id": "resp_example_5",
  "answer": "관련된 교내 혜택을 찾지 못했어요. 다른 말로 다시 물어보거나 아래 버튼을 눌러 보세요.",
  "benefit_cards": [],
  "cost_cards": [],
  "exam_cards": [],
  "dday_badges": [],
  "sources": [],
  "quick_actions": [
    {
      "label": "신청 가능한 장학금",
      "prompt": "지금 신청 가능한 장학금 알려줘"
    },
    {
      "label": "비교과 프로그램",
      "prompt": "신청 가능한 비교과 프로그램 알려줘"
    }
  ],
  "called_tools": [
    "search_campus_benefits"
  ],
  "chart_image": null
}
```

---

## 항목 설명

### 응답 전체

| 항목 | 뜻 | 화면 |
|---|---|---|
| `session_id` | 대화 번호 | 표시하지 않음. 저장했다가 다음 요청에 보냄 |
| `response_id` | 응답 번호 | 표시하지 않음 |
| `answer` | 답변 본문 | 말풍선 |
| `benefit_cards` | 교내 혜택 | 혜택 카드, 상세 화면 |
| `cost_cards` | 응시료와 실부담액 | 금액 카드 |
| `exam_cards` | 자격증 시험 일정 | 일정 카드 |
| `dday_badges` | 마감까지 남은 날 | D-Day 배지 |
| `sources` | 출처 | 출처 배지와 링크 |
| `quick_actions` | 다음 질문 버튼 | `label`을 표시하고, 누르면 `prompt`를 `message`로 전송 |
| `called_tools` | 사용한 도구 | 표시하지 않아도 됨 |
| `chart_image` | 비교 차트 이미지, 없으면 `null` | 값이 있을 때만 표시 |

### `benefit_cards`

| 항목 | 뜻 |
|---|---|
| `id` | 공지 번호. `dday_badges`의 `benefit_id`와 짝을 맞춤 |
| `category` | `교내_장학`, `교내_비교과`, `교내_복지` |
| `title` | 공지 제목 |
| `deadline` | `2027-01-25` 같은 날짜, `상시`, `원문 확인 필요` 중 하나 |
| `status` | 아래 표 참고 |
| `target`, `benefit`, `how_to_apply`, `note` | 대상, 혜택, 신청방법, 비고 |
| `source_url` | 원문 링크 |
| `updated_at` | 데이터를 확인한 날짜 |

| `status` | 표시할 문구 | D-Day |
|---|---|---|
| `open` | 신청 가능 | 있음 |
| `closed` | 마감 | 없음 |
| `always` | 상시 | 없음 |
| `check_required` | 원문 확인 필요 | 없음 |

### `dday_badges`

`d_day`가 `28`이면 "D-28", `0`이면 "오늘 마감"으로 표시합니다. 음수는 오지 않습니다.

### `cost_cards`

| 항목 | 뜻 |
|---|---|
| `item_name` | 시험 이름. 필기와 실기는 카드가 나뉨 |
| `official_fee` | 정식 응시료(원) |
| `school_support`, `government_support` | 교내 지원, 정부 지원. **`null`은 "확인 안 됨", `0`은 "지원 없음"** |
| `condition` | 지원 조건. 없으면 빈 글자 |
| `out_of_pocket` | 예상 실부담액 |
| `saved_amount` | 절약액 |

두 지원금이 모두 `null`이면 "실부담액"보다 "정식 응시료"로 보여 주는 편이 정확합니다.

### `exam_cards`

| 항목 | 뜻 |
|---|---|
| `name` | 시험 이름 |
| `schedule_status` | `confirmed` 확정, `always` 상시시험, `check_required` 확인 필요 |
| `rounds` | 회차별 일정. `confirmed`가 아니면 `[]`이므로 링크를 안내 |
| `source_url` | 공식 사이트 링크 |

`rounds` 한 건의 항목입니다. 날짜는 `null`일 수 있습니다.

| 항목 | 뜻 |
|---|---|
| `round`, `stage` | 회차, 단계(필기·실기 등) |
| `registration_periods` | 접수 기간 목록. 각각 `start`(시작일)와 `end`(마감일). 두 번 이상일 수 있음 |
| `exam_start`, `exam_end` | 시험 기간 |
| `result_date` | 발표일 |
| `d_day` | 접수 마감까지 남은 날. 마감됐으면 `null` |

### `sources`

`title`은 출처 제목, `url`은 링크, `label`은 화면에 표시할 배지 문구입니다. `type`에 따라 배지 색을 다르게 할 수 있습니다.

| `type` | `label` |
|---|---|
| `hrdk_official` | `[HRDK 공식]` |
| `school_rag` | `[학교 공지 RAG]` |
| `web_search` | `[실시간 웹 검색]` |
| `official_site` | `[공식 사이트]` |

## 오류 응답

상태 코드가 200이 아니면 오류입니다. `response.ok`로 확인합니다.

| 상태 코드 | 언제 | 내용 |
|---|---|---|
| 400 | 빈칸만 보냄 | `{"error": "질문을 입력해 주세요."}` |
| 422 | `message`가 없거나, 빈 글자이거나, 1,000자를 넘음 | FastAPI 기본 형식 `{"detail": [...]}` |
| 500 | OpenAI나 DB 오류 | `{"error": "답변을 만들지 못했어요. 잠시 후 다시 시도해 주세요."}` |

`error`가 있으면 그대로 보여줘도 됩니다. 422의 `detail`은 개발자용이므로 화면에 보여주지 않습니다.

## 기다리는 시간

답변은 평균 약 4초, 길면 6초 정도 걸립니다(2026-12-29, 개발용 모델로 측정). 로딩 표시가 필요합니다.

## 서버 상태 확인

`GET /api/health` → 정상이면 200 `{"status": "ok", "benefit_count": 104}`, DB에 연결할 수 없으면 503 `{"status": "error", "benefit_count": 0}`

---

## 맞춤 혜택 (`POST /api/recommend`)

첫 화면에서 고른 학생 정보를 보내면, 홍이가 먼저 건네는 말과 맞는 혜택을 돌려줍니다.

```json
{
  "grade": 3,
  "department": "글로벌경영전공",
  "interests": ["장학금·지원금"]
}
```

```json
{
  "greeting": "3학년이시네요. 8일 뒤 마감되는 장학금이 있어요.",
  "benefits": [
    {
      "card": { "id": "in_2026_016", "title": "2027-1 교내장학금 7종 신청", "...": "혜택 카드와 같은 형식" },
      "reason": "2026-2 재학생을 위한 교내 등록금 감면 장학금이에요.",
      "check": "2027-1 복학자·10학점 미만 초과학기 제외",
      "interest_match": true,
      "department_match": false
    }
  ],
  "dday_badges": [{ "benefit_id": "in_2026_016", "deadline": "2027-01-07", "d_day": 8 }]
}
```

- `grade`는 1~5입니다. `department`와 `interests`는 `app/recommend.py`의 목록에 있는 이름만 받습니다. 이름을 바꾸면 `static/index.html`도 함께 바꿔야 합니다.
- `benefits`는 보여줄 순서대로 옵니다. 내 학과 전용이거나 관심 분야에 맞는 공지가 먼저이고, 그 안에서 마감이 가까운 순서입니다.
- 맞는 혜택이 없으면 `benefits`는 `[]`이고, `greeting`에 안내 문구가 옵니다.
- 처음에는 약 3초 걸립니다. 같은 정보로 다시 요청하면 저장한 결과를 바로 보냅니다.
- 오류: 목록에 없는 학과·관심 분야 400, 형식이 틀리면 422, 추천 실패 500 (`{"error": "안내 문구"}`, 422는 FastAPI 기본 형식)

## 곧 열릴 수 있는 혜택 (`upcoming_benefits`)

`/api/chat` 응답에 들어 있습니다. 장학금, 취업, 교육 혜택을 찾는 질문에만 채워지고, 그 밖에는 빈 목록입니다.

```json
{"upcoming_benefits": [{"card": {"title": "세종 기초영어 비교과 9개 강좌", "deadline": "2026-03-27", "status": "closed"}, "expected_month": 3}]}
```

- `card`는 지난 공지이고, 모든 항목은 `benefit_cards`와 같습니다. 위 예시는 일부만 적었습니다.
- `expected_month`는 지난 마감일로 예상한 달입니다. 확정된 일정이 아니라는 안내를 꼭 함께 보여 주세요.
