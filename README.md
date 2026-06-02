# AI 비전 기반 지능형 재고 자율 운영 시스템

병원·물류창고처럼 사람이 직접 물건을 꺼내가는 환경에서,
카메라가 선반 접근을 감지해 재고 변화를 자동으로 추적하고 유통기한(FEFO)을 관리하는 시스템.

---
## 프로젝트 구조
```
backend/                      ← FastAPI 백엔드 (Mongo / MySQL / Redis)
frontend/                     ← React/Vite 대시보드
edge/                         ← 현장(On-Premise) 컴포넌트
  ├── device_control_api/     ← DCA — FastAPI, 플로터·AI 중계
  ├── plotter_ws/             ← ROS2 워크스페이스 (CoreXY + Z 서보 + 카메라 + MQTT)
  └── docs/                   ← Plotter/CAD, MQTT API, build manual 등
vision/                       ← AI/비전 (모션 추론 + SSS forward)
  ├── pipeline/ · detectors/ · logic/
  ├── api/ (DCA·SSS·BE 클라이언트)
  ├── config/ · weights/ · models/
  └── docs/                   ← AI quick start, calibration, monitoring 등
infra/                        ← Docker, Nginx, Mosquitto, MySQL/Mongo 시드
exec/                         ← 제출·시연·복원 자료
docs/                         ← cross-cutting 문서 (ADR, API, 다이어그램, runbook)
tools/                        ← 통합/유틸 스크립트 (gitignored venv)
```

## 문서

| 영역 | 위치 |
|---|---|
| 아키텍처 결정 (ADR) | [`docs/adr/`](docs/adr/) |
| API 명세 (DCA·MQTT·SSS·legacy) | [`docs/api/`](docs/api/) |
| 다이어그램 (시스템·시퀀스·ERD) | [`docs/diagrams/`](docs/diagrams/) |
| 운영 plan · runbook | [`docs/plan/`](docs/plan/) |
| 프로젝트 컨텍스트 (01~07) | [`docs/project/`](docs/project/) |
| 제출 문서 (요구사항·API·ERD) | [`docs/submission/`](docs/submission/) |
| 시연 시나리오 | [`docs/demo/demo_scenario_v2.md`](docs/demo/demo_scenario_v2.md) (v1 historical: [`demo_scenario_v1.md`](docs/demo/demo_scenario_v1.md)) |
| 임베디드 (DCA·플로터·MQTT API·CAD) | [`edge/docs/`](edge/docs/) |
| AI / Vision (quick start·calibration·monitoring) | [`vision/docs/`](vision/docs/) |
| 인프라 가이드 (EC2 setup·runbook) | [`infra/docs/`](infra/docs/) |
| 시연·제출 자료 (porting·db_dumps·infra-frozen) | [`exec/`](exec/) |
| **Frontend 배포·환경 변수·빌드** | [`frontend/README.md`](frontend/README.md) |
| **Frontend 역할별 사용 매뉴얼** (현장·운영·관리자·AI 모니터) | [`frontend/docs/manual/`](frontend/docs/manual/) |
| **Frontend 시연 시나리오** (Field / Ops Manager) | [`frontend/docs/presentation/scenarios/`](frontend/docs/presentation/scenarios/) |
| **Frontend 발전 방향** (외부 인수자 자료) | [`frontend/docs/future_directions.md`](frontend/docs/future_directions.md) |
| Frontend 설계 인덱스 (architecture·specs·wireframes) | [`frontend/docs/`](frontend/docs/) |
| Backend README | [`backend/README.md`](backend/README.md) |
| HW 캘리브레이션 실측 (작업영역·카메라·복귀 정확도) | [`docs/hw_calibration_measurements.md`](docs/hw_calibration_measurements.md) |

---

## 시스템 개요

```
현장 로컬 (On-Premise)
────────────────────────────────────────
고정 카메라
    ↓ 사람 감지
모션 추론 PC (YOLO + MediaPipe)
    ↓ 선반 접근 확정
기업 분석 서버 (OCR + Depth 분석)
    ↓ 재고 변화 산출
장비 제어 서버 → Jetson → 플로터 카메라

클라우드 (AWS)
────────────────────────────────────────
FastAPI 백엔드 → MongoDB / MySQL / Redis
    ↓ 실시간 Push
웹 대시보드 (Socket.io)
```

---

## 참여 파트

| 파트 | 담당 범위 |
|---|---|
| 프론트엔드 | 대시보드 UI, 실시간 Push |
| 백엔드 | FastAPI, MongoDB / MySQL / Redis |
| AI | YOLO, MediaPipe, OCR, Depth 추론 |
| HW | Jetson, OAK-D Pro, MQTT |
| 인프라 | AWS EC2, Docker |

---