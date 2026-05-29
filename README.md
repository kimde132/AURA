# AURA — AI 비전 기반 지능형 재고 자율 운영 시스템

병원·물류창고처럼 사람이 직접 물건을 꺼내가는 환경에서,
카메라가 선반 접근을 감지해 재고 변화를 자동으로 추적하고 유통기한(FEFO)을 관리하는 시스템.

> **처음 받으신 분은 [`HANDOVER.md`](HANDOVER.md) 부터** — Prerequisites · 5분 빠른 시작 · 테스트 · 트러블슈팅 한 곳에 정리.

---

## 빠른 시작

| 대상 | 진입점 | 내용 |
|---|---|---|
| **처음 받은 분 (전 영역 5–10분)** | [`HANDOVER.md`](HANDOVER.md) | Prerequisites · Docker Compose 기동 · 테스트 · 자주 발생하는 문제 |
| **운영자 — 빌드·기동·복원** | [`exec/README.md`](exec/README.md) | Docker Compose 빌드, DB 시드, `.env` 비밀값 발급, DB 덤프 복원 |
| **개발자 — 인수인계** | [`docs/project/06_handover_guide.md`](docs/project/06_handover_guide.md) | 5분 오리엔테이션, 컴포넌트 4개, 코드 워크스루 |
| **로컬 개발 환경** | [`docs/runbooks/local_setup.md`](docs/runbooks/local_setup.md) | 로컬 PC 셋업, mock/real 모드 전환 |
| **EC2 운영 환경** | [`docs/runbooks/ec2_real_mode_demo.md`](docs/runbooks/ec2_real_mode_demo.md) | EC2에서 real-mode 기동 절차 |
| **분석 서버 직접 구현** | [`analysis_server/README.md`](analysis_server/README.md) | 분석 서버(SSS) 구현 가이드 + 인터페이스 명세 위치 |

---

## 시스템 구성

```
현장 로컬 (On-Premise)
────────────────────────────────────────
고정 카메라
    ↓ 사람 감지
모션 추론 PC (YOLO + MediaPipe)
    ↓ 선반 접근 확정
분석 서버 (SSS — OCR + Depth) ← 인수자 구현 영역 (analysis_server/)
    ↓ 재고 변화 산출
장비 제어 서버 DCA → Jetson → 플로터 카메라

클라우드 (AWS)
────────────────────────────────────────
FastAPI 백엔드 → MongoDB / MySQL / Redis
    ↓ 실시간 Push
웹 대시보드 (Socket.io)
```

컴포넌트별 역할·통신 경로는 [`docs/project/06_handover_guide.md`](docs/project/06_handover_guide.md) §1 참조.

---

## 주요 기능

| 기능 | 설명 | 핵심 컴포넌트 |
|---|---|---|
| **선반 접근 자동 감지** | 고정 카메라로 사람 동선·자세를 분석해 선반에 손이 닿는 순간만 스캔 트리거 (불필요한 스캔 억제) | YOLO + MediaPipe pose ([action_recognition/](action_recognition/)) |
| **로봇 카메라 자율 스캔** | CoreXY 플로터에 카메라를 얹어 선반 좌표를 다중 section 순회. TSP planner 로 이동 거리 최소화 | ROS2 + MQTT ([edge/plotter_ws/](edge/plotter_ws/)), [edge/device_control_api/](edge/device_control_api/) |
| **재고 절대값 reconcile** | 외부 분석 서버(SSS, OCR + Depth)가 반환한 SKU/수량을 절대값으로 받고, delta·이벤트는 BE 가 계산 | [analysis_server/](analysis_server/) (인수자 구현), [backend/](backend/) |
| **FEFO 유통기한 관리** | `batch = (section, sku, expiry_date)` 단위로 보관. 출고/알림 모두 expiry_date 오름차순 우선 | [backend/](backend/) |
| **실시간 알림 + Change Stream** | 재고 부족·유통기한 임박을 APScheduler 잡으로 평가하고, MongoDB Change Stream → Socket.io 로 대시보드에 즉시 push | FastAPI + MongoDB rs0 + Socket.io |
| **운영 대시보드** | section/zone/site 계층 뷰, KPI · 알림 · 스캔 이력 · 다크모드 · ko/en i18n · 시연 narrative 자동 재생 | [frontend/](frontend/) (Vite + vanilla JS) |
| **RBAC + JWT 인증** | super_admin / ops_manager / viewer 등 역할 기반 권한, super_admin 은 모든 zone 자동 부여 | [backend/](backend/) |
| **운영 통계 리포트** | 정형 KPI 리포트 + Top SKU 30일 수요 선형회귀 예측 + PDF/CSV 내보내기 (LLM 원인분석은 backend 미구현, gated stub) | [frontend/src/components/operationalStats/](frontend/src/components/operationalStats/) |

상세 시퀀스·도메인 모델은 [`docs/diagrams/`](docs/diagrams/), [`docs/api/`](docs/api/) 참조.

---

## 디렉토리 구조

```
backend/                        FastAPI 백엔드 (Mongo / MySQL / Redis)
frontend/                       Vite + vanilla JS 대시보드 (자체 hash router)
edge/                           현장(On-Premise) 컴포넌트
  ├── device_control_api/         DCA — FastAPI, 플로터·AI 중계
  └── plotter_ws/                 ROS2 워크스페이스 (CoreXY + Z 서보 + 카메라 + MQTT)
action_recognition/             현장 행동 인식 (YOLO + MediaPipe pose, 선반 접근 판정)
analysis_server/                외부 분석 서버 (SSS — 인수자 구현 영역, README만 제공)
infra/                          Docker, Nginx, Mosquitto, MySQL/Mongo 시드
exec/                           운영·배포 매뉴얼 + DB 덤프 + infra-frozen 스냅샷
docs/                           통합 문서 (전 영역 cross-cutting + 컴포넌트별)
tools/                          통합/유틸 스크립트
```

---

## 문서 인덱스

모든 문서는 루트 [`docs/`](docs/) 아래로 통합되어 있습니다.

| 영역 | 위치 |
|---|---|
| 운영·배포 매뉴얼 | [`exec/`](exec/) |
| 로컬·EC2 runbook | [`docs/runbooks/`](docs/runbooks/) |
| API 명세 (Backend REST · DCA · MQTT · SSS) | [`docs/api/`](docs/api/) |
| 시스템 다이어그램 (아키텍처·시퀀스·ERD) | [`docs/diagrams/`](docs/diagrams/) |
| 프로젝트 컨텍스트 (01 개요 → 06 인수인계) | [`docs/project/`](docs/project/) |
| 요구사항·통합 API·ERD 양식 | [`docs/submission/`](docs/submission/) |
| 프론트엔드 (specs · architecture · wireframes · manual) | [`docs/frontend/`](docs/frontend/) |
| 임베디드 (Plotter CAD · MQTT API · build manual · DCA 내부 문서) | [`docs/edge/`](docs/edge/) |
| 행동 인식 (quick start · calibration · monitoring) | [`docs/action_recognition/`](docs/action_recognition/) |
| 인프라 / 배포 매뉴얼 | [`docs/project/05_infrastructure.md`](docs/project/05_infrastructure.md), [`exec/porting_manual.md`](exec/porting_manual.md) |

---

## 기술 스택 요약

| 영역 | 스택 |
|---|---|
| Backend | Python 3.11, FastAPI, MongoDB (Motor), MySQL (SQLAlchemy async), Redis, Socket.io, APScheduler |
| Frontend | Vite, vanilla JS, Bootstrap, Chart.js, Three.js |
| Action Recognition | YOLO, MediaPipe, OpenCV |
| Edge / HW | ROS2, MQTT (Mosquitto), Jetson, OAK-D Pro 카메라 |
| Infra | Docker Compose, Nginx, AWS EC2 |
| Analysis Server (SSS — 인수자 구현) | 자유 — multipart HTTP 서버이면 됨 |

상세 버전은 [`docs/project/01_project_context.md`](docs/project/01_project_context.md) 참조.