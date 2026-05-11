# AI 비전 기반 지능형 재고 자율 운영 시스템

병원·물류창고처럼 사람이 직접 물건을 꺼내가는 환경에서,
카메라가 선반 접근을 감지해 재고 변화를 자동으로 추적하고 유통기한(FEFO)을 관리하는 시스템.

---
## 프로젝트 구조
```
ai/
backend/
onpremise/embedded/
  ├── device_control_api/    ← Device Control API (FastAPI)
  │   ├── app/
  │   │   ├── main.py
  │   │   ├── routers/
  │   │   │   ├── move.py
  │   │   │   ├── shot.py
  │   │   │   ├── analyze.py
  │   │   │   ├── submit.py
  │   │   │   └── events.py
  │   │   ├── services/
  │   │   │   ├── mqtt.py
  │   │   │   ├── s3.py
  │   │   │   ├── homography.py
  │   │   │   └── depth.py
  │   │   └── core/
  │   │       └── config.py
  │   ├── .env.example
  │   └── requirements.txt
  │
  └── jetson/                ← Jetson 코드
      ├── motor_control/     ← 모터 제어
      ├── depth_inference/   ← Depth Anything V2 추론
      └── camera/            ← RGB Camera 트리거
frontend/
infra/
docs/
```

## 문서 구조

| 문서 | 설명 |
|---|---|
| [01. 요구사항 명세](docs/external/01_요구사항_명세.md) | 배경, 목적, 용어 정의, 기능 요구사항, 비기능 요구사항 |
| [00. 프로젝트 개요](docs/internal/00_프로젝트_개요.md) | 시스템 아키텍처, 기술 스택, 아키텍처 결정 근거 |
| [01. 핵심 개념 정의](docs/internal/01_핵심_개념_정의.md) | 기술 도메인 용어 정의 |
| [02. MVP 범위](docs/internal/02_MVP_범위.md) | 기능 ID별 MVP/Post-MVP 분류 |
| [03. 기능 명세](docs/internal/03_기능_명세/) | 도메인별 요구사항 + 기능 명세 통합 |
| [04. 화면 설계](docs/internal/04_화면_설계.md) | 대시보드 레이아웃, 메뉴 구조, 컴포넌트 명세 |
| [05. 개발 일정](docs/internal/05_개발_일정.md) | Sprint별 태스크 및 담당 |
| [06. 하드웨어/인프라](docs/internal/06_하드웨어_인프라.md) | Jetson, OAK-D Pro, MQTT 구성 |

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