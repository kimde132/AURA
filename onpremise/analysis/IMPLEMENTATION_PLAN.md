# SSS (Section Scan Server) 구현 계획서

> 작성일: 2026-05-17  
> 담당: develop/analysis 브랜치

---

## 1. 전체 구현 범위 및 목표

### 목표
플로터가 촬영한 선반 구역 이미지에서 상품 바코드를 인식하여
재고 스캔 결과(아이템 목록, 수량, 신뢰도, 다음 액션)를 반환하는 HTTP API 서버 구현.

### 위치
`onpremise/analysis/` — 온프레미스 환경에서 독립 실행되는 마이크로서비스.  
개발 중에는 EC2 GPU 서버에 Docker로 배포, 운영 시 온프레미스 서버 단독 실행.

### 구현 범위
| 항목 | 내용 |
|------|------|
| API | POST /analyze/overview, POST /analyze/retry |
| 바코드 인식 | pyzbar (primary) |
| 객체 탐지 fallback | OpenCV contour detection |
| 신뢰도 기반 next_action 결정 로직 | confidence > 0.7 → SUCCESS / < 0.7 → RETRY / retry_count ≥ 3 → UNKNOWN |
| Docker 컨테이너화 | Dockerfile + docker-compose 연동 |
| 테스트 | pytest 단위 테스트 + 수동 HTTP 테스트 클라이언트 |

---

## 2. 기술 스택 선택 근거

| 기술 | 선택 이유 |
|------|-----------|
| **FastAPI** | 기존 onpremise/embedded/device_control_api 와 동일 프레임워크. 팀 내 일관성 유지, async I/O 지원. |
| **pyzbar** | ZBar 라이브러리 Python 바인딩. CPU만으로 동작, 1D/2D 바코드 지원, 정확도 높음. libzbar0 시스템 패키지 의존. |
| **opencv-python-headless** | 이미지 전처리(CLAHE, 모폴로지 연산), contour 탐지, headless 빌드로 GUI 의존성 없음. |
| **numpy** | OpenCV/pyzbar 이미지 배열 처리. |
| **python-multipart** | FastAPI multipart/form-data 파싱. |
| **uvicorn** | FastAPI ASGI 서버, 기존 device_control_api 와 동일. |
| **pydantic-settings** | .env 기반 설정 관리, 기존 패턴 유지. |
| **pytest + httpx** | 단위/통합 테스트. |

---

## 3. 디렉토리 구조

```
onpremise/analysis/
├── IMPLEMENTATION_PLAN.md       # 본 문서
├── Dockerfile                   # 컨테이너 빌드 정의
├── .env.example                 # 환경변수 샘플
├── .gitignore
├── requirements.txt             # Python 의존성
├── app/
│   ├── __init__.py
│   ├── main.py                  # FastAPI 앱 진입점
│   ├── core/
│   │   ├── __init__.py
│   │   └── config.py            # pydantic-settings 기반 설정
│   ├── api/
│   │   ├── __init__.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── router.py        # v1 라우터 집계
│   │       └── analyze.py       # /analyze 엔드포인트
│   ├── models/
│   │   ├── __init__.py
│   │   └── analysis.py          # 요청/응답 Pydantic 모델
│   ├── services/
│   │   ├── __init__.py
│   │   └── analyze_service.py   # 핵심 분석 비즈니스 로직
│   └── detectors/
│       ├── __init__.py
│       ├── barcode_detector.py  # pyzbar 기반 바코드 인식
│       └── contour_detector.py  # OpenCV contour 기반 영역 탐지
├── tests/
│   ├── __init__.py
│   ├── test_analyze_overview.py
│   └── test_analyze_retry.py
└── scripts/
    └── test_client.py           # 수동 HTTP 테스트 클라이언트
```

---

## 4. API 스펙

### 공통
- Base URL: `http://<host>:9000`
- Content-Type (요청): `multipart/form-data`
- Content-Type (응답): `application/json`

---

### POST /analyze/overview

선반 구역 전체 촬영 이미지에서 모든 아이템을 탐지한다.

#### Request Fields
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| image | File | Y | 촬영 이미지 (JPEG/PNG) |
| scan_id | int | Y | 스캔 세션 ID |
| section_id | int | Y | 선반 구역 ID |
| frame_id | int | N | 프레임 번호 (기본 0) |
| zone_id | str | N | 세부 존 식별자 |
| x_mm | float | N | 플로터 X 좌표 (mm) |
| y_mm | float | N | 플로터 Y 좌표 (mm) |
| z_mm | float | N | 플로터 Z 좌표 (mm) |
| camera_id | str | N | 카메라 식별자 |
| calibration_id | str | N | 캘리브레이션 프로파일 ID |

#### Response
```json
{
  "success": true,
  "scan_id": 1,
  "section_id": "S-1",
  "detected_item_count": 3,
  "next_action": "SUCCESS",
  "items": [
    {
      "item_id": "ITEM-001",
      "barcode": "8801234567890",
      "quantity": 2,
      "confidence": 0.92,
      "bbox": [120, 80, 320, 160]
    }
  ]
}
```

---

### POST /analyze/retry

바코드 인식 실패 아이템에 대해 재촬영 분석한다.

#### Request Fields
| 필드 | 타입 | 필수 | 설명 |
|------|------|------|------|
| image | File | Y | 재촬영 이미지 |
| scan_id | int | Y | 스캔 세션 ID |
| section_id | int | Y | 선반 구역 ID |
| target_item_id | int | Y | 재시도 대상 아이템 ID |
| retry_count | int | Y | 현재 재시도 횟수 |
| zone_id | str | N | 세부 존 식별자 |
| x_mm | float | N | 플로터 X 좌표 |
| y_mm | float | N | 플로터 Y 좌표 |
| z_mm | float | N | 플로터 Z 좌표 |
| camera_id | str | N | 카메라 식별자 |
| calibration_id | str | N | 캘리브레이션 프로파일 ID |
| overview_x_mm | float | N | overview 당시 X 좌표 (참조용) |
| overview_y_mm | float | N | overview 당시 Y 좌표 (참조용) |
| overview_z_mm | float | N | overview 당시 Z 좌표 (참조용) |

#### Response
```json
{
  "success": true,
  "scan_id": 1,
  "section_id": "S-1",
  "detected_item_count": 1,
  "next_action": "RETRY",
  "items": [
    {
      "item_id": "ITEM-001",
      "barcode": null,
      "quantity": 1,
      "confidence": 0.35,
      "bbox": [200, 100, 400, 220]
    }
  ]
}
```

---

## 5. 분석 로직 상세

### 5-1. 바코드 인식 메인 (pyzbar)

```
입력: image_data (bytes)
출력: list[BarcodeResult]

1. bytes → numpy array → cv2.imdecode
2. 그레이스케일 변환 (BGR → GRAY)
3. pyzbar.decode(gray_image) 실행
4. 미탐지 시 원본 컬러 이미지로 재시도
5. 탐지된 각 바코드:
   - data.decode("utf-8") → barcode 문자열
   - rect (left, top, width, height) → bbox [x1, y1, x2, y2]
   - quality 값 → confidence = min(quality / 100.0, 0.99)
   - quality=0 이면 confidence = 0.92 (기본값)
```

### 5-2. 객체 탐지 fallback (OpenCV contour)

pyzbar가 아무것도 탐지하지 못했을 때 실행.  
바코드가 있을 가능성이 있는 직사각형 영역만 반환하며, 바코드 값은 반환하지 못한다.

```
1. 그레이스케일 변환
2. Otsu 이진화
3. 모폴로지 닫기 연산 (kernel: 21×7) — 바코드 스트라이프 패턴 결합
4. findContours (RETR_EXTERNAL, CHAIN_APPROX_SIMPLE)
5. 각 컨투어:
   - boundingRect 추출
   - 면적 > 500px², 가로 > 세로 (바코드 형태 필터)
   - confidence = 0.35 (고정 — 바코드 미판독 영역)
```

### 5-3. retry 전처리 강화

retry 엔드포인트에서는 pyzbar 실행 전 추가 전처리 적용.

```
1. 그레이스케일
2. CLAHE (clipLimit=2.0, tileGridSize=8×8) — 국소 대비 향상
3. 가우시안 블러 (3×3) — 노이즈 제거
4. pyzbar 실행
5. 실패 시 반전 이미지(bitwise_not)로 재시도
6. 실패 시 contour fallback
```

### 5-4. next_action 결정 로직

```
retry_count >= 3
  → next_action = "UNKNOWN"

else if items 비어있음
  → next_action = "RETRY"

else if 모든 items의 confidence > 0.7
  → next_action = "SUCCESS"

else (하나라도 confidence <= 0.7)
  → next_action = "RETRY"
```

**임계값 기준**
| 범위 | 의미 |
|------|------|
| confidence > 0.7 | 바코드 판독 성공 — 신뢰 가능 |
| 0.3 ≤ confidence ≤ 0.7 | 부분 탐지 / 미판독 — 재시도 필요 |
| confidence < 0.3 | 사실상 탐지 실패 |

---

## 6. EC2 GPU 서버 배포 방법

### 전제 조건
- EC2 인스턴스에 Docker, Docker Compose 설치 완료
- 보안 그룹에서 TCP 9000 인바운드 허용 (온프레미스 → EC2)
- `/home/ubuntu/app/.env` 에 환경변수 설정

### 배포 절차

```bash
# 1. EC2 접속 후 리포 업데이트
cd /home/ubuntu/app/S14P31S302
git pull origin develop/analysis

# 2. analysis 서비스만 단독 빌드 & 실행
docker compose build analysis
docker compose up -d analysis

# 3. 상태 확인
docker compose ps analysis
docker compose logs -f analysis

# 4. 헬스체크
curl http://localhost:9000/
```

### GPU 비고
- pyzbar/OpenCV는 CPU 연산 → GPU 불필요
- 향후 딥러닝 기반 탐지 추가 시 nvidia-docker 고려

---

## 7. docker-compose 연동 방법

### docker-compose.yml 추가 서비스 블록

```yaml
  analysis:
    build: ./onpremise/analysis
    container_name: analysis
    ports:
      - "9000:9000"
    env_file:
      - /home/ubuntu/app/.env
    networks:
      - app-network
    restart: unless-stopped
```

### device_control_api 연동

`device_control_api/.env` (또는 공유 .env) 에서 SSS_BASE_URL 을 docker 네트워크 내부 주소로 변경:

```env
SSS_BASE_URL=http://analysis:9000
ANALYSIS_MOCK_MODE=false
```

---

## 8. 단계별 구현 순서

| 단계 | 작업 내용 | 커밋 메시지 예시 |
|------|-----------|-----------------|
| 1 | 계획서 작성 (본 문서) | `docs: SSS 구현 계획서 작성` |
| 2 | 프로젝트 뼈대 생성 (Dockerfile, .env.example, requirements.txt, app/__init__ 등) | `chore: analysis 서비스 프로젝트 뼈대 생성` |
| 3 | 설정 모듈 (core/config.py) + Pydantic 모델 (models/analysis.py) | `feat: analysis 서비스 설정 및 도메인 모델 정의` |
| 4 | 바코드 탐지기 구현 (detectors/barcode_detector.py) | `feat: pyzbar 기반 바코드 탐지기 구현` |
| 5 | contour fallback 탐지기 구현 (detectors/contour_detector.py) | `feat: opencv contour fallback 탐지기 구현` |
| 6 | 분석 서비스 구현 (services/analyze_service.py) + next_action 로직 | `feat: 분석 서비스 및 next_action 결정 로직 구현` |
| 7 | API 라우터 구현 (api/v1/analyze.py, router.py) + main.py | `feat: /analyze/overview, /analyze/retry API 엔드포인트 구현` |
| 8 | 단위 테스트 작성 (tests/) | `test: analyze 서비스 단위 테스트 추가` |
| 9 | docker-compose 연동 및 수동 테스트 스크립트 | `chore: docker-compose analysis 서비스 연동 및 테스트 클라이언트 추가` |

---

## 9. 테스트 방법

### 단위 테스트 (pytest)

```bash
cd onpremise/analysis
pip install -r requirements.txt
pytest tests/ -v
```

### 로컬 서버 실행 후 수동 테스트

```bash
# 서버 실행
uvicorn app.main:app --host 0.0.0.0 --port 9000 --reload

# 테스트 클라이언트 실행 (다른 터미널)
python scripts/test_client.py http://localhost:9000

# Swagger UI
open http://localhost:9000/docs
```

### Docker 빌드 테스트

```bash
docker build -t analysis-server .
docker run --rm -p 9000:9000 analysis-server
curl http://localhost:9000/
```

### 통합 테스트 (device_control_api → analysis)

```bash
# docker-compose 에서 둘 다 실행
docker compose up -d analysis device_control

# device_control /analyze/overview 호출 → analysis 서버로 forward 확인
curl -X POST http://localhost:8001/analyze/overview \
  -F "image=@test.jpg" \
  -F "scan_id=1" \
  -F "section_id=1" \
  -F "frame_id=0"
```
