# Project: 홍익대학교 세종캠퍼스 교내외 혜택 탐색 챗봇 (`hongik-sejong-benefit-bot`)

## 1. 프로젝트 목표 및 일정
- **목표:** 대학생(홍익대 세종캠퍼스 중심)이 놓치기 쉬운 교내외 장학금·지원금·비교과·자격증 혜택을 한 번에 탐색하고, **[정식 응시료 - (교내 지원 + 정부 지원) = 예상 실부담액]**과 신청 가이드를 제공하는 **버튼 위주의 액션 유도형 웹 챗봇**.
- **차별화:** 서울캠퍼스 전용 혜택의 세종캠퍼스 교차지원 불가 등 조건을 명확히 구분하고, 출처 배지(`[HRDK 공식]` / `[학교 공지 RAG]` / `[실시간 웹 검색]`) 및 원문 링크를 반드시 제공.
- **발표일:** 2026-12-31 (MVP·시연 완성도 최우선, 로그인/권한 기능 제외).
- **팀 구성:** 2인 (개발 1명: `app/`, `scripts/`, DB·배포 / 디자인 1명: `static/` UI·CSS·JS·발표자료).

## 2. 기술 스택 및 절대 규칙
- **AI 프레임워크 미사용:** LangChain, LlamaIndex 등 절대 사용하지 않는다. 순수 Python + 최신 `openai` 공식 SDK만 사용한다.
- **LLM API:** OpenAI **Responses API** (`client.responses.create()`).
  - 모델명·추론 강도는 코드에 하드코딩하지 않고 `.env`의 `OPENAI_MODEL`, `REASONING_EFFORT`로 제어한다.
  - 개발·테스트 기본: `gpt-6-luna` / 발표·시연 메인: `gpt-6.1-terra` (`reasoning.effort`: `low` 또는 `medium`) / 백업: `gpt-5.4-mini`, `gpt-4.1-mini`.
  - `gpt-live-*`, `*-healthcare` 모델은 사용하지 않는다.
- **임베딩:** `text-embedding-3-small` (1,536차원 고정, 적재·질의 동일 모델 사용).
- **백엔드:** FastAPI (`app/main.py`, `app/schemas.py`, `app/rag.py`, `app/hrdk.py`, `app/web_search.py`, `app/mcp_config.py`, `app/chatbot.py`, `app/prompts.py`).
- **프론트엔드:** 순수 HTML / CSS / JS (`static/`). 디자인 팀원이 수정하기 쉽도록 빌드 도구(Vite/React 등)를 쓰지 않는다.
- **벡터 DB:** PostgreSQL + `pgvector` (Docker 컨테이너 `edupgvector`, 볼륨 `vpg`).
  - 로컬 개발 중에는 기존 실행 중인 `edupgvector` 컨테이너(`localhost:5432`, DB `edudb`, User `edu`)를 그대로 사용한다.
  - 드라이버: `psycopg[binary]` + `pgvector`. 접속 정보는 모두 `.env`에서 읽는다.
  - 코사인 유사도 계산 시 `<=>`는 거리(distance)이므로 반드시 **`1 - (embedding <=> %s::vector)`**를 사용한다.
- **대화 관리:** `previous_response_id` 또는 `session_id` 기반 멀티턴 유지. 질문·호출된 도구 목록·응답 시간을 `chat_logs` 테이블에 기본 로그로 기록한다.

## 3. 도구(Tools) 설계 원칙 (Responses API)
1. **내부 함수 (`type: "function"`):** `search_campus_benefits`
   - `pgvector` 코사인 유사도 검색 + `category` 등 RDB `WHERE` 필터링, Top-K 반환.
   - 데이터는 세종캠퍼스 대상만 수집했으므로 `campus` 컬럼·필터는 두지 않는다. 본문에 `세종 지원 가능 여부 원문 확인 필요`(또는 같은 뜻의 문구)가 있으면 답변에서 그대로 안내한다.
   - `deadline` 기반 `d_day`는 LLM이 계산하지 않고 Python `date.today()` 기준으로 `app/rag.py`에서 정확히 계산해 반환한다.
2. **외부 MCP:** `get_exam_info`, `search_certificates` (`type: "function"`)
   - 우리 서버가 HRDK MCP 서버(무인증 Streamable HTTP)에 직접 요청한다(`app/hrdk.py`). `type: "mcp"`는 쓰지 않는다. 같은 질문 12번에서 평균 16.4초, 최대 74.9초가 걸려 직접 호출(평균 4.0초)로 바꿨다. (`docs/troubleshooting.md` 14번)
   - 엔드포인트: `https://openapi.hrdkorea.or.kr/mcp/qual` (응시수수료·시험일정·합격률·전공별 자격증 검색). 주소와 ON/OFF는 `app/mcp_config.py`와 `.env`의 `ENABLE_MCP_HRDK_QUAL`로 관리한다.
   - 분당 30회 제한이 있어 같은 조회는 하루 동안 저장한 결과를 다시 쓴다.
   - 해외취업(`mcp/overseas`)은 연수과정 데이터가 조회되지 않아 연결하지 않고 월드잡플러스를 안내한다.
3. **빌트인 툴:**
   - `web_search`: `app/web_search.py`의 `search_web` 함수 안에서만 부른다. 자주 묻는 시험(토익·컴활·워드)의 응시료는 공식 공지로 확인한 값을 저장해 쓴다. DB에 없는 최신 공지, 청년 국가기술자격 응시료 50% 지원 등 외부 혜택 검색 (`.ac.kr`, `.go.kr` 등 공식 도메인 우선, `url_citation` 링크 필수 표시).
   - 실부담액은 `calculate_cost`(`app/chatbot.py`)와 `app/hrdk.py`에서 Python으로 계산한다. 비교 차트(`code_interpreter`)는 필요할 때 추가한다.

## 4. 백엔드-프론트엔드 API 계약 (`app/schemas.py`)
`/api/chat` 응답은 단순 텍스트가 아닌 아래 구조화된 JSON으로 반환해, 디자인 팀원이 `static/`에서 카드·배지·유도 버튼을 자유롭게 렌더링할 수 있게 한다.
- `session_id` / `response_id`: 멀티턴 유지용 식별자
- `answer`: 마크다운/텍스트 본문 답변
- `cost_cards`: 예상 지원금·실부담액 비교 카드 배열 (항목명, 정식 비용, 교내/정부 지원, 실부담액, 절약액)
- `dday_badges`: 마감일 및 Python 계산 `d_day` 배지 배열
- `sources`: 출처 구분 배지(`[HRDK 공식]` / `[학교 공지 RAG]` / `[실시간 웹 검색]` / `[공식 사이트]`) + 클릭 가능한 원문 URL
- `quick_actions`: 답변 하단에 표시할 다음 액션 유도 버튼 배열 (라벨, 클릭 시 전송할 프롬프트)
- `called_tools`: 이번 턴에 호출된 도구 목록
- `chart_image`: (선택) 비교 차트 이미지 URL 또는 base64

`/api/recommend`는 학년·학과·관심 분야를 받아 먼저 알려줄 혜택(`greeting`, `benefits`, `dday_badges`)을 반환한다. 모델은 공지의 조건만 읽고, 학생과의 비교·정렬·인사말의 숫자는 Python이 처리한다(`app/recommend.py`). 학생 정보는 브라우저에만 저장하고 서버에는 저장하지 않는다.

## 5. 디렉터리 구조
```text
.
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI 엔트리포인트, 정적 파일 서빙, /api/chat, /api/health
│   ├── config.py        # .env 로드
│   ├── db.py            # psycopg 커넥션 및 pgvector 등록
│   ├── schemas.py       # API 요청/응답 Pydantic 스키마 (프론트-백엔드 계약)
│   ├── rag.py           # 임베딩 생성, 하이브리드 검색(WHERE + cosine similarity), D-Day 계산
│   ├── recommend.py     # 맞춤 혜택: 학생 정보에 맞는 혜택과 먼저 건네는 말
│   ├── hrdk.py          # HRDK MCP 조회, 응시료·시험 일정 카드 생성
│   ├── web_search.py    # 공식 사이트 웹 검색, 확인해 둔 응시료
│   ├── mcp_config.py    # 외부 MCP 서버 주소 (환경변수로 ON/OFF 가능)
│   ├── chatbot.py       # Responses API Orchestrator, 멀티턴, 도구 호출 파싱, 로깅
│   └── prompts.py       # 시스템 프롬프트 (캠퍼스 교차지원 경고, 출처 배지·버튼 생성 규칙)
├── scripts/
│   ├── init_db.sql      # extension, 테이블, 인덱스 DDL
│   └── ingest_csv.py    # CSV → 임베딩 → pgvector 적재 (id 기준 Upsert)
├── data/
│   └── campus_benefits.csv
├── static/
│   ├── assets/          # 아이콘, 로고, 빈 상태 이미지 등 디자인 에셋
│   ├── index.html
│   ├── style.css
│   └── app.js
├── docker-compose.yml   # OCI 배포용 (로컬 개발 시 기존 edupgvector 사용)
├── Dockerfile
├── requirements.txt
├── .env                 # 커밋 금지 (.gitignore)
├── .env.example
└── CLAUDE.md
```

## 6. 코딩 및 검증 규칙
- 변경 후에는 `python -m py_compile` 또는 `/api/health` 호출로 기본 동작을 확인한다.
- `.env`, API 키, 실제 DB 비밀번호는 절대 커밋하거나 코드에 노출하지 않는다.
- ARM 서버(OCI) 호환을 위해 OS 종속 패키지가 무거운 라이브러리는 피한다.
- Git 브랜치 전략: `main` 보호, 기능 작업은 `feat/...`, 디자인 작업은 `design/...` 브랜치에서 진행.