# 운영 배포용 백엔드 이미지.
# - 빌드 컨텍스트: backend/ (docker-compose.yml의 build: ./backend)
# - 외부 포트는 nginx 뒤로 숨김 (compose에서 ports 미노출)
# - 환경변수는 docker-compose의 env_file(.env)로 주입되므로 ENV/ARG에 비밀값을 박지 않는다.

FROM python:3.11-slim

# Python 런타임 옵션
#   PYTHONDONTWRITEBYTECODE: 컨테이너에서 .pyc 불필요
#   PYTHONUNBUFFERED:        docker logs 에 stdout/stderr 즉시 반영
#   PIP_NO_CACHE_DIR:        이미지 크기 축소
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# 의존성 레이어 — requirements.txt 변경 없을 때 캐시 재사용
COPY requirements.txt ./
RUN pip install -r requirements.txt

# 애플리케이션 소스
COPY . .

EXPOSE 8000

# / 엔드포인트(health_check)로 컨테이너 상태 감시.
# slim 이미지에 curl 이 없어 stdlib 의 urllib 사용.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request, sys; \
sys.exit(0 if urllib.request.urlopen('http://localhost:8000/', timeout=3).status == 200 else 1)"

# 운영 기준 실행 (--reload 미포함 — 로컬 개발은 venv 로 직접 uvicorn 실행)
CMD ["uvicorn", "app.main:socket_app", "--host", "0.0.0.0", "--port", "8000"]
