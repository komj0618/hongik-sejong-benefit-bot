"""외부 MCP 서버 설정. .env에서 켜고 끌 수 있다.

우리 서버가 MCP 서버에 직접 요청한다. (app/hrdk.py)
"""

import os

import app.config  # noqa: F401  (.env를 먼저 읽는다)

# HRDK(한국산업인력공단): 국가자격증 응시료, 시험 일정, 합격률
HRDK_QUAL_URL = "https://openapi.hrdkorea.or.kr/mcp/qual"
HRDK_QUAL_ENABLED = os.getenv("ENABLE_MCP_HRDK_QUAL", "false").lower() == "true"
