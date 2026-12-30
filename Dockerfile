# 홍이 서버를 도커 이미지로 만드는 설계도
FROM python:3.13-slim

# D-Day를 한국 날짜로 계산하도록 시간대를 맞춘다. (서버의 기본 시간대는 한국이 아니다)
ENV TZ=Asia/Seoul
# print로 남긴 오류가 docker logs에 바로 보이게 한다.
ENV PYTHONUNBUFFERED=1

WORKDIR /code

# 패키지를 먼저 설치해 두면, 코드만 바꿨을 때 다시 설치하지 않아 빠르다.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 필요한 폴더만 복사한다. API 키가 있는 .env는 넣지 않는다.
COPY app ./app
COPY scripts ./scripts
COPY data ./data
COPY static ./static

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
