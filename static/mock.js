/* 예시 답변: 서버 없이 화면을 확인할 때 쓴다. app.js의 USE_MOCK이 true일 때만 사용한다.
   - 토익, 마감, 확인필요, 자격증, 없음: docs/api_examples.md의 예시 1~5
   - 장학금, 비교과, 복지: CSV의 실제 공지로 만든 예시 (답변 문구는 직접 쓴 것) */

const MOCK = {
  "토익": {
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
  },
  "마감": {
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
        "source_url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do",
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
        "source_url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do",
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
        "url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "2026-2 세종 기숙사 추가모집",
        "url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do",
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
  },
  "확인필요": {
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
  },
  "자격증": {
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
        "title": "정보처리기사 응시수수료·시험일정",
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
      "get_exam_fee",
      "get_exam_schedule"
    ],
    "chart_image": null
  },
  "없음": {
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
  },
  "장학금": {
    "session_id": "demo-session",
    "response_id": "mock_scholarship",
    "answer": "마감 전인 장학금을 찾았어요. 장학금마다 조건이 다르니 **지원 대상**을 먼저 확인해 보세요.",
    "benefit_cards": [
      {
        "id": "in_2026_016",
        "category": "교내_장학",
        "title": "2027-1 교내장학금 7종 신청",
        "deadline": "2027-01-07",
        "status": "open",
        "target": "2026-2 재학생, 외국인은 학과 별도신청, 2027-1 복학자 및 10학점 미만 초과학기 제외",
        "benefit": "홍익인간·자주·창조·협동·정진·한마음·면학 등록금 감면",
        "how_to_apply": "한국장학재단 https://www.kosaf.go.kr 1차 국가장학금 신청 시 연계, 1/7 18시, 서류/가구원 동의1/14 18시",
        "note": "성적우수4종(정진 제외) 봉사10시간(6/1~11/30), 4학년/5년제5학년 예외. 성적 장학만 희망 시 가구원 동의 불필요, 등록 후 휴학 시 유지, 미등록 휴학 소멸. 공지 목록 번호: 1025.",
        "source_url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do?mode=view&articleNo=160665&article.offset=50&articleLimit=10&noCat=24",
        "updated_at": "2026-12-23"
      },
      {
        "id": "in_2026_026",
        "category": "교내_장학",
        "title": "조형대학 해외공모전 등록비·운송비 지원",
        "deadline": "2027-01-07",
        "status": "open",
        "target": "세종 조형대 디자인융합5팀·영상애니5팀, 전원 재학생, 휴학·유예·수료·외부인 제외, 교수 인정 해외공모전",
        "benefit": "팀당 최대50만원 등록/출품/운송비 실비, 본인 명의 카드 및 원화 증빙",
        "how_to_apply": "kjs1971@hongik.ac.kr 서명 신청서·계획서·지도교수 추천서, 결과 서류 1/17 23:59 kimjy@hongik.ac.kr",
        "note": "지출일 원문 2025/7/19~2027/1/10(확인 필요), 한국 주최 제외, 증빙·통장·팀보고·개인설문, 이중지원 불가. 044-860-2262. 공지 목록 번호: 936.",
        "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=157608&noCat=32",
        "updated_at": "2026-12-23"
      },
      {
        "id": "in_2026_003",
        "category": "교내_장학",
        "title": "2027-1 홍익챌린지 14기 모집",
        "deadline": "2027-01-11",
        "status": "open",
        "target": "학부 3학년 이상(4학기 등록, 66학점 이상), 평점3.0 이상, 등록금 납부 재학생, 휴학·졸업유예 제외. 장학금 직전15학점 이상 및 성적경고 없음, 초과학기 전액납부",
        "benefit": "최대10팀, 개인·2인팀, 팀당350만원(활동비200만원, 완료 후 비교과 장학금150만원, 활동비 전환 가능), 9학점 인정",
        "how_to_apply": "1/11 13시까지 sy0831@hongik.ac.kr 신청서·계획서 HWP 및 서명 PDF, 전학기 성적표",
        "note": "2027/3/1~6/11, 전공/일반선택 인정은 지도교수 소속에 따라 결정, 재학 중 1회, 결과2/5, 7월 시상. 공지 목록 번호: 1068.",
        "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161665&noCat=513",
        "updated_at": "2026-12-23"
      },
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
    "dday_badges": [],
    "sources": [
      {
        "type": "school_rag",
        "title": "2027-1 교내장학금 7종 신청",
        "url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do?mode=view&articleNo=160665&article.offset=50&articleLimit=10&noCat=24",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "조형대학 해외공모전 등록비·운송비 지원",
        "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=157608&noCat=32",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "2027-1 홍익챌린지 14기 모집",
        "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161665&noCat=513",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "2026 어학인증시험 응시장학금",
        "url": "https://inno.hongik.ac.kr/career/boardview/1/907",
        "label": "[학교 공지 RAG]"
      }
    ],
    "quick_actions": [
      {
        "label": "토익 응시료 지원",
        "prompt": "토익 시험 응시료 지원받을 수 있어?"
      }
    ],
    "called_tools": [
      "search_campus_benefits"
    ],
    "chart_image": null
  },
  "비교과": {
    "session_id": "demo-session",
    "response_id": "mock_program",
    "answer": "비교과 프로그램을 찾았어요. 신청 전에 일정과 참여 조건을 확인해 보세요.",
    "benefit_cards": [
      {
        "id": "in_2026_002",
        "category": "교내_비교과",
        "title": "2026 세종한두리캠퍼스 브랜드 디자인 공모전",
        "deadline": "2027-01-03",
        "status": "open",
        "target": "시민 및 참여대학 학생(홍익대 세종 포함), 개인 또는 3인 이내 팀",
        "benefit": "마스코트 디자인 대상300만원 1팀, 최우수100만원 2팀, 우수30만원 3팀",
        "how_to_apply": "www.handuricontest.com 12/23 오픈, 1/3 23:59 마감",
        "note": "수상작 공식 마스코트 활용 가능, 1/13 시상 예정. 044-860-1163, gjh0726@korea.ac.kr. 공지 목록 번호: 1074.",
        "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161775&noCat=32",
        "updated_at": "2026-12-23"
      },
      {
        "id": "in_2026_004",
        "category": "교내_비교과",
        "title": "HUSS 창업 부트캠프 HIVE Local Value Makers",
        "deadline": "2027-01-04",
        "status": "open",
        "target": "HUSS 디지털경제 컨소시엄 대학생12명, 세종 예비창업자 만40세 미만6명, 창업·바이브코딩 경험 권장",
        "benefit": "숙식·강의 무료, 멘토링, 사업기획 및 바이브코딩, IR 상금50/20/10만원, 참여 마일리지 장학금",
        "how_to_apply": "공지 구글폼/QR, 1/4 15시까지",
        "note": "2027/1/18~20 베스트웨스턴 세종, 노트북 지참. 결과1/7. 044-860-2806 pmy626@hongik.ac.kr. 공지 목록 번호: 1067.",
        "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161600&noCat=514",
        "updated_at": "2026-12-23"
      },
      {
        "id": "in_2026_015",
        "category": "교내_비교과",
        "title": "2026년 12월 취업·진로 온라인 1:1 집중컨설팅",
        "deadline": "원문 확인 필요",
        "status": "check_required",
        "target": "서울·세종 학부생 및 학번 있는 졸업생, 본교 학부 졸업 후 대학원 재학생 가능",
        "benefit": "무료 온라인 1:1 자기소개서·면접·진로·UX/UI·BX/BI 포트폴리오·해외취업 상담, 마일리지",
        "how_to_apply": "구글 예약, 선착순 1시간 단위 하루 최대2시간, SMS 확정, 자료 사전 제출",
        "note": "12/1~30 Webex/Zoom/Meet, 취소 2일 전(진로4일, 주말은 금요일 오전), 노쇼 당월·다음달 제한, 만족도 조사. 044-860-2634. 공지 목록 번호: 1026.",
        "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?article.offset=50&articleLimit=10&articleNo=160667&mode=view",
        "updated_at": "2026-12-23"
      }
    ],
    "cost_cards": [],
    "exam_cards": [],
    "dday_badges": [],
    "sources": [
      {
        "type": "school_rag",
        "title": "2026 세종한두리캠퍼스 브랜드 디자인 공모전",
        "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161775&noCat=32",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "HUSS 창업 부트캠프 HIVE Local Value Makers",
        "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=161600&noCat=514",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "2026년 12월 취업·진로 온라인 1:1 집중컨설팅",
        "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?article.offset=50&articleLimit=10&articleNo=160667&mode=view",
        "label": "[학교 공지 RAG]"
      }
    ],
    "quick_actions": [
      {
        "label": "신청 가능한 장학금",
        "prompt": "지금 신청할 수 있는 장학금 있어?"
      }
    ],
    "called_tools": [
      "search_campus_benefits"
    ],
    "chart_image": null
  },
  "복지": {
    "session_id": "demo-session",
    "response_id": "mock_welfare",
    "answer": "세종 학생이 쓸 수 있는 복지 혜택을 찾았어요.",
    "benefit_cards": [
      {
        "id": "in_2026_012",
        "category": "교내_복지",
        "title": "학부 재학생 생성형 AI Platform 서비스 개시",
        "deadline": "상시",
        "status": "always",
        "target": "본교 학부 재학생, 휴학 제외",
        "benefit": "GPT·Claude·Gemini 대화/분석, 무료 모델 및 개인 크레딧 제공",
        "how_to_apply": "MY HONGIK 상단 AI Platform 또는 https://aichat.hongik.ac.kr",
        "note": "2026/12/1~2027/11/30, 매월1일 크레딧 초기화, 모델·한도 변동 가능, 고객센터 1:1. 공지 목록 번호: 1035.",
        "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=160880&noCat=500",
        "updated_at": "2026-12-23"
      },
      {
        "id": "in_2026_058",
        "category": "교내_복지",
        "title": "세종 메이커랜드 장비 이용 안내",
        "deadline": "상시",
        "status": "always",
        "target": "세종 재학생 학생 인증",
        "benefit": "3D/2D프린터·레이저 장비 무료 이용",
        "how_to_apply": "메이커랜드 홈페이지 교육 신청→교육·자격 검증→전날17시까지 예약→승인→결제 면제",
        "note": "문정도서관 0층·4층 평일10~17시, 044-860-2413. 공지 목록 번호: 739.",
        "source_url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do",
        "updated_at": "2026-12-23"
      },
      {
        "id": "in_2026_017",
        "category": "교내_복지",
        "title": "세종 학생상담센터 옴니핏 스트레스 측정",
        "deadline": "상시",
        "status": "always",
        "target": "세종캠퍼스 학생",
        "benefit": "맥파·뇌파 기반 스트레스·집중도 측정, 약1분, 선택 상담, 친구 동반 가능",
        "how_to_apply": "평일 사전 전화예약 044-860-2433",
        "note": "학생회관 G104, 운영기간 별도 명시 없음. 공지 목록 번호: 1023.",
        "source_url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=160590&noCat=32",
        "updated_at": "2026-12-23"
      }
    ],
    "cost_cards": [],
    "exam_cards": [],
    "dday_badges": [],
    "sources": [
      {
        "type": "school_rag",
        "title": "학부 재학생 생성형 AI Platform 서비스 개시",
        "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=160880&noCat=500",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "세종 메이커랜드 장비 이용 안내",
        "url": "https://www.hongik.ac.kr/kr/education/notice-undergrad.do",
        "label": "[학교 공지 RAG]"
      },
      {
        "type": "school_rag",
        "title": "세종 학생상담센터 옴니핏 스트레스 측정",
        "url": "https://www.hongik.ac.kr/kr/newscenter/notice.do?mode=view&articleNo=160590&noCat=32",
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
};

// 질문에 들어 있는 말로 예시를 고른다. 위에서부터 먼저 맞는 것을 쓴다.
const MOCK_RULES = [
  [/오류/, null],                          // "오류"라고 입력하면 오류 화면을 볼 수 있다.
  [/토익|TOEIC/i, "토익"],
  [/기숙사/, "마감"],
  [/전산실|신문/, "확인필요"],
  [/기사|자격증|응시료/, "자격증"],
  [/장학/, "장학금"],
  [/비교과|취업/, "비교과"],
  [/복지|시설/, "복지"],
];

// 실제로는 서버가 하는 마감일 계산. 발표 날에 열어도 D-Day가 맞게 한다.
function updateDeadlines(data) {
  const today = new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Seoul" }).format(new Date());
  data.dday_badges = [];
  for (const card of data.benefit_cards) {
    if (!/^\d{4}-/.test(card.deadline)) continue;
    const d_day = Math.round((new Date(card.deadline) - new Date(today)) / 86400000);
    card.status = d_day >= 0 ? "open" : "closed";
    if (d_day >= 0) data.dday_badges.push({ benefit_id: card.id, deadline: card.deadline, d_day });
  }
  return data;
}

async function mockAnswer(message) {
  await new Promise((done) => setTimeout(done, 900));   // 로딩 화면 확인용
  const rule = MOCK_RULES.find(([pattern]) => pattern.test(message));
  if (rule && rule[1] === null) throw new Error("오류 화면 확인용");
  return updateDeadlines(structuredClone(MOCK[rule ? rule[1] : "없음"]));
}

// 맞춤 혜택 예시. 실제 서버와 달리 학과·관심 분야는 비교하지 않는다.
async function mockRecommend(profile) {
  await new Promise((done) => setTimeout(done, 900));
  const data = updateDeadlines(structuredClone(MOCK["장학금"]));
  const benefits = data.benefit_cards.filter((card) => card.status === "open").map((card) => ({
    card, reason: "세종캠퍼스 재학생을 위한 혜택이에요.", check: "자세한 조건은 원문 확인", interest_match: false, department_match: false,
  }));
  const first = data.dday_badges[0];
  const greeting = first
    ? `${profile.grade}학년이시네요. ${first.d_day === 0 ? "오늘" : `${first.d_day}일 뒤`} 마감되는 장학금이 있어요.`
    : `${profile.grade}학년이시네요. 지금은 딱 맞는 혜택이 없어요. 궁금한 혜택을 물어보세요.`;
  return { greeting, benefits, dday_badges: data.dday_badges };
}
