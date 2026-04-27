# Smart Inventory Backend

AI 비전 기반 지능형 재고 자율 운영 시스템의 FastAPI 백엔드.
천장 카메라(YOLO) 진입 감지 + 플로터 카메라(Raspberry Pi) OCR 유통기한 인식을 기반으로
재고를 자동 관리한다.

## 로컬 실행

```bash
# 1. 가상환경 생성 및 활성화
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate

# 2. .env.example → .env 복사 후 값 입력
cp .env.example .env

# 3. 앱 실행
uvicorn app.main:app --reload
```

기동 후 헬스체크: `GET http://localhost:8000/`
