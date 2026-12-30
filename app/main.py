"""FastAPI 서버.

실행: uvicorn app.main:app --reload
접속: http://127.0.0.1:8000
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.chatbot import chat
from app.config import BASE_DIR
from app.db import connect
from app.recommend import DEPARTMENTS, INTERESTS, recommend
from app.schemas import ChatRequest, ChatResponse, RecommendRequest, RecommendResponse

app = FastAPI(title="홍익대 세종캠퍼스 혜택 챗봇")


@app.post("/api/chat", response_model=ChatResponse)
def chat_api(req: ChatRequest):
    message = req.message.strip()
    if not message:
        return JSONResponse(status_code=400, content={"error": "질문을 입력해 주세요."})
    try:
        return chat(message, req.session_id, req.department)
    except Exception as e:
        # 자세한 원인은 서버에만 남기고, 화면에는 안내 문구만 보낸다.
        print(f"[답변 실패] {type(e).__name__}: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": "답변을 만들지 못했어요. 잠시 후 다시 시도해 주세요."},
        )


@app.post("/api/recommend", response_model=RecommendResponse)
def recommend_api(req: RecommendRequest):
    """학생 정보에 맞는 혜택을 먼저 알려준다."""
    if req.department not in DEPARTMENTS or any(i not in INTERESTS for i in req.interests):
        return JSONResponse(status_code=400, content={"error": "학과와 관심 분야를 다시 골라 주세요."})
    try:
        return recommend(req)
    except Exception as e:
        print(f"[추천 실패] {type(e).__name__}: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": "맞춤 혜택을 불러오지 못했어요. 잠시 후 다시 시도해 주세요."},
        )


@app.get("/api/health")
def health():
    """서버와 DB가 정상인지 확인한다."""
    try:
        with connect() as conn:
            row = conn.execute("SELECT count(*) AS n FROM campus_benefits").fetchone()
        return {"status": "ok", "benefit_count": row["n"]}
    except Exception as e:
        print(f"[DB 연결 실패] {type(e).__name__}: {e}")
        return JSONResponse(status_code=503, content={"status": "error", "benefit_count": 0})


# 화면 파일. "/"가 모든 주소를 받으므로 /api 주소들보다 뒤에 둔다.
app.mount("/", StaticFiles(directory=BASE_DIR / "static", html=True), name="static")
