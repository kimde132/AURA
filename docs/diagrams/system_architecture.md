# 시스템 아키텍처 — 전체 컴포넌트 관계도

## 디렉토리 영역 분류 (repo top-level)

| 디렉토리 | 영역 | 비고 |
|---|---|---|
| [`backend/`](../../backend/) | cloud BE (FastAPI) | 단일 인스턴스. mongo/mysql/redis 연결 |
| [`frontend/`](../../frontend/) | 대시보드 FE (Vite + Vanilla JS) | 단일 SPA |
| [`edge/`](../../edge/) | on-premise edge | DCA (device_control_api), 플로터 ROS2 (plotter_ws) |
| [`vision/`](../../vision/) | **우리 자체 AI/CV pipeline** (사람 감지·행동 분석) | YOLOX-S + VLM. 결과를 DCA `/event/access` 로 push |
| (외부 SSS) | **외부 enterprise barcode/OCR scan** (`paymentinapp.iptime.org:9000`) | repo 코드 없음. client만 [edge/device_control_api/app/clients/analysis_server.py](../../edge/device_control_api/app/clients/analysis_server.py) |

광의의 "vision/scan" 영역이 두 군데로 나뉜다: **사람 측 인식 = vision/**, **박스 측 인식 = 외부 SSS**. 디렉토리 이름의 모호함 (vision/ 가 우리 자체 AI 만 가리키는 좁은 의미) 은 인지된 채로 backlog — 향후 통합 재구성 시 `ai/` 로 재정렬 검토.

```mermaid
%%{init: {"flowchart": {"defaultRenderer": "elk"}} }%%
flowchart LR
    subgraph OP["온프레미스 (현장)"]
        Camera["고정 카메라"]
        AI["AI 서버"]
        DCA["DCA(:8001)"]
        Mosquitto["Mosquitto-MQTT"]
        Jetson["Jetson+플로터"]
        SSS["기업SSS(:9000)"]
    end

    subgraph CL["클라우드 (AWS EC2)"]
        nginx["nginx :443"]
        BE["클라우드백엔드(:8000)"]
        FE["프론트대시보드"]
        subgraph DB["DB"]
            MongoDB[("MongoDB")]
            MySQL[("MySQL")]
            Redis[("Redis")]
        end
    end

    S3[("AWS S3")]

    Camera -->|"영상 스트림"| AI
    AI -->|"/event/access, /scan-queue"| DCA
    AI -.->|"/get-position"| DCA
    AI -->|"/internal/ai/settings-sync"| BE
    DCA <-->|"MQTT"| Mosquitto
    Mosquitto <-->|"MQTT"| Jetson
    Jetson -->|"/internal/snap"| DCA
    DCA -->|"/analyze/overview, /retry"| SSS
    DCA -->|"/internal/scan/{scan_id}/image"| BE
    DCA -->|"/internal/scan/result"| BE
    DCA -->|"/internal/scan/state"| BE
    DCA -->|"/events/access relay"| BE
    DCA -->|"/internal/sections"| BE
    BE <--> MongoDB
    BE <--> MySQL
    BE <--> Redis
    BE -->|"PUT image"| S3
    FE -.->|"GET presigned URL"| S3
    nginx --> BE
    BE -->|"Socket.io"| FE
```

## 주요 연결 설명

| 화살표 | 설명 |
|---|---|
| DCA → BE `/internal/sections` | 섹션 좌표 조회 (ADR-047: MySQL 직접 접근 제거) |
| BE ↔ MySQL | SKU·섹션·구역·유저 등 정형 데이터 CRUD |
| BE ↔ MongoDB | 스캔 결과·재고 이벤트·배치 데이터 저장 |
| BE ↔ Redis | JWT 블랙리스트, 알림 상태 캐시 |
| DCA → BE `/internal/scan/{scan_id}/image` | 스캔 캡처 이미지 업로드 (motion_service에서 fire-and-forget, BE가 S3 PUT + image_assets INSERT — `scan_image_upload_dca.md`) |
| DCA → BE `/internal/scan/state` | 스캔 진행 단계 push (accepted/moving/scanning/analyzing/finished/error, ADR-039) |
| BE → S3 PUT image | image_assets.s3_url에 key 저장 |
| FE -.-> S3 GET | inventory 응답의 presigned URL로 이미지 직접 다운로드 |
| FE → DCA `/move, /set-position, /shot-image` | 대시보드 수동 플로터 제어 / 섹션 캘리브레이션 |
| AI -.-> DCA `/get-position` | 섹션 등록 시 현재 플로터 좌표 조회 (스캔 흐름 외) |

## 컴포넌트 설명

| 컴포넌트 | 위치 | 역할 |
|---|---|---|
| 고정 카메라 | 온프레미스 | 선반 앞 영상 캡처 |
| AI 서버 | 온프레미스 | 인원 감지, 스캔 트리거, settings-sync |
| DCA :8001 | 온프레미스 | 게이트웨이: 큐 관리, Jetson 제어, SSS 분석 호출, 백엔드 relay, 대시보드 수동 제어 수신 |
| Mosquitto MQTT | 온프레미스 | DCA ↔ Jetson MQTT 브로커 |
| Jetson + 플로터 | 온프레미스 | XY/Z 이동 실행, 이미지 캡처 |
| 기업 SSS :9000 | 온프레미스 | 이미지 분석, next_action 반환 (stateless) |
| MySQL | 클라우드 EC2 | BE 전용. skus, sections, zones, users, alerts |
| Redis | 클라우드 EC2 | BE 전용. JWT 블랙리스트, 알림 상태 캐시 (expiry/stock) |
| nginx :443 | 클라우드 EC2 | TLS 종단, 리버스 프록시 |
| 클라우드 백엔드 :8000 | 클라우드 EC2 | 재고 비즈니스 로직, 알림 스케줄러 |
| MongoDB | 클라우드 EC2 | batches, inventory_events, scan_items, scan_sessions |
| AWS S3 | AWS 매니지드 | 스캔 캡처 이미지 저장. BE가 PUT, FE가 presigned URL로 직접 GET |
| 프론트 대시보드 | 클라우드 EC2 | Socket.io 실시간 수신, 재고 현황 표시, 수동 장비 제어, S3 presigned URL로 이미지 표시 |

## SSS_MODE 전환 (ADR-039)

| SSS_MODE | 스캔 루프 주체 | SSS 엔드포인트 |
|---|---|---|
| `enterprise` (현재) | DCA (`/scan-queue`) | `http://paymentinapp.iptime.org:9000` |
| `local` (레거시) | DCA (`/scan-queue`) | `http://52.78.20.134:9000` (GPU EC2, 자체 SSS 삭제됨) |

> 두 모드 모두 DCA 주도 루프. SSS는 이미지를 받아 분석 후 next_action만 반환 (stateless).  
> Mock 전환: `/mock-control` 페이지에서 런타임 ON/OFF (ADR-046).
