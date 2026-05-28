# AURA — AI 비전 기반 지능형 재고 자율 운영 시스템

병원·물류창고처럼 사람이 직접 물건을 꺼내가는 환경에서,
카메라가 선반 접근을 감지해 재고 변화를 자동으로 추적하고 유통기한(FEFO)을 관리하는 시스템.

> 본 저장소는 인수인계용 스냅샷입니다. 운영자/개발자가 즉시 빌드·기동·인수할 수 있도록 문서를 정리했습니다.

---

## 빠른 시작

| 대상 | 진입점 | 내용 |
|---|---|---|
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

## 디렉토리 구조

```
backend/                        FastAPI 백엔드 (Mongo / MySQL / Redis)
frontend/                       React/Vite 대시보드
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
| 인프라 (EC2 setup · runbook) | [`docs/infra/`](docs/infra/) |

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