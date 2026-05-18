# 시스템 아키텍처 — 전체 컴포넌트 관계도

```mermaid
graph LR
    subgraph OP["온프레미스 (현장)"]
        Camera["고정 카메라"]
        AI["AI 서버"]
        DCA["DCA(:8001)"]
        Mosquitto["Mosquitto-MQTT"]
        Jetson["Jetson+플로터"]
        SSS["기업SSS(:9000)"]
        Redis_D[("Redis-DCA용")]
    end

    subgraph CL["클라우드 (AWS EC2)"]
        nginx["nginx :443"]
        BE["클라우드백엔드(:8000)"]
        MongoDB[("MongoDB")]
        MySQL[("MySQL")]
        Redis_B[("Redis-BE용")]
        FE["프론트대시보드"]
    end

    %% 카메라 → AI
    Camera -->|"영상 스트림"| AI

    %% AI → DCA / 백엔드
    AI -->|"POST /event/access"| DCA
    AI -->|"POST /scan-queue"| DCA
    AI -->|"POST /internal/ai/settings-sync"| BE

    %% DCA ↔ Jetson (MQTT + HTTP)
    DCA <-->|"plotter/cmd, plotter/res"| Mosquitto
    Mosquitto <-->|"plotter/cmd, plotter/res"| Jetson
    Jetson -->|"POST /internal/snap"| DCA

    %% DCA → 기업 SSS (DCA 주도, 역호출 없음)
    DCA -->|"POST /analyze/overview, /retry"| SSS
    SSS -->|"next_action 응답"| DCA

    %% DCA → 클라우드 백엔드
    DCA -->|"POST /internal/scan/result 외"| BE

    %% DCA 로컬 DB
    DCA <--> Redis_D
    DCA -->|"section 좌표 조회"| MySQL

    %% 클라우드 내부
    nginx --> BE
    BE <--> MongoDB
    BE <--> MySQL
    BE <--> Redis_B
    BE -->|"ChangeStream→Socket.io"| FE
```

## 컴포넌트 설명

| 컴포넌트 | 위치 | 역할 |
|---|---|---|
| 고정 카메라 | 온프레미스 | 선반 앞 영상 캡처 |
| AI 서버 | 온프레미스 | 인원 감지, 스캔 트리거, settings-sync |
| DCA :8001 | 온프레미스 | 게이트웨이: 큐 관리, Jetson 제어, SSS forward, 백엔드 relay |
| Mosquitto MQTT | 온프레미스 | DCA ↔ Jetson MQTT 브로커 |
| Jetson + 플로터 | 온프레미스 | XY/Z 이동 실행, 이미지 캡처 |
| 기업 SSS :9000 | 온프레미스 | 이미지 분석, next_action 결정 |
| Redis (DCA용) | 온프레미스 | person_count 캐시, asyncio.Queue |
| nginx :443 | 클라우드 EC2 | TLS 종단, 리버스 프록시 |
| 클라우드 백엔드 :8000 | 클라우드 EC2 | 재고 비즈니스 로직, 알림 스케줄러 |
| MongoDB | 클라우드 EC2 | batches, inventory_events, scan_items, scan_sessions |
| MySQL | 클라우드 EC2 | skus, sections, zones, users, alerts (정형 데이터) |
| Redis (BE용) | 클라우드 EC2 | JWT 블랙리스트, 재고 상태 캐시 |
| 프론트 대시보드 | 클라우드 EC2 | Socket.io 실시간 수신, 재고 현황 표시 |

## SSS_MODE 전환 (ADR-039)

| SSS_MODE | 스캔 루프 주체 | SSS 엔드포인트 |
|---|---|---|
| `enterprise` (현재) | DCA (`/scan-queue`) | `http://paymentinapp.iptime.org:9000` |
| `local` (레거시) | DCA (`/scan-queue`) | `http://52.78.20.134:9000` (GPU EC2, 자체 SSS 삭제됨) |

> 두 모드 모두 DCA 주도 루프. SSS는 이미지 분석 + next_action 반환만 담당 (역호출 없음).  
> Mock 전환: `/mock-control` 페이지에서 런타임 ON/OFF (ADR-046).
