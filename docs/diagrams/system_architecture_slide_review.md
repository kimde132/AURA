# 시연 슬라이드용 시스템 아키텍처 — 검토/보완안

발표 슬라이드 07 "시스템 아키텍처" 그림을 현재 코드와 대조해 정합성을 맞춘 버전.
원본 슬라이드는 박스 색/배치가 더 다듬어져 있으므로 발표 자체는 원본 사용 권장.
이 파일은 **어디에 라벨/점선을 보완하면 멘트와 그림이 맞아떨어지는지 확인하는 용도**.

기존 종합 다이어그램은 [system_architecture.md](system_architecture.md) 참조.

## 변경점 요약

| 항목 | 원본 슬라이드 | 보완안 |
|---|---|---|
| Mongo ↔ Backend | 단방향 화살표만 | `Change Stream` 라벨 추가 (realtime 메커니즘 명시) |
| Backend → Dashboard | 화살표만 | `Socket.io push` 라벨 추가 |
| VLM 라벨 | `Cosmos` | `VLM Cosmos-Reason2` — 청중 인지성 |
| Section Scan Server | 일반 박스 | 점선 박스 — 외부 컴포넌트 시각 구분 |
| Jetson + Plotter | `move & capture` | `ROS2 nodes` 한 줄 추가 |
| DCA → NGINX | 일반 화살표 | 굵은 화살표 — 온프렘↔클라우드 경계 강조 |

## 다이어그램

```mermaid
%%{init: {"flowchart": {"defaultRenderer": "elk"}} }%%
flowchart LR
    subgraph OP["On-Premise"]
        subgraph ST["Scan Trigger"]
            CAM["고정 카메라 RGB"]
            ADS["Access Detection Server<br/>YOLO + MediaPipe<br/>VLM Cosmos-Reason2"]
        end

        subgraph SCAN["Scan"]
            DCA["Device Control API<br/>FastAPI Gateway"]
            MQ["Mosquitto MQTT Broker"]
            JET["Jetson + Plotter<br/>ROS2 nodes<br/>move/capture"]
        end

        subgraph ANL["Analysis (외부)"]
            SSS["Section Scan Server<br/>Barcode + OCR + Counting"]
        end
    end

    subgraph CL["AWS Cloud (EC2 / Docker)"]
        NGINX["NGINX Reverse Proxy"]
        BE["Cloud Backend API<br/>FastAPI"]
        WEB["Web Dashboard"]

        subgraph DB["Database"]
            MONGO[("MongoDB<br/>events, scan items")]
            REDIS[("Redis cache")]
            MYSQL[("MySQL<br/>sections, users")]
        end

        S3[("S3 Object Storage")]
    end

    CAM -->|"Video Stream"| ADS
    ADS -->|"POST /scan-queue"| DCA
    DCA <-->|"cmd / res"| MQ
    MQ -->|"move-action"| JET
    DCA -->|"/overview, /retry"| SSS
    SSS -.->|"detected-items, next-action"| DCA

    DCA ==>|"HTTP inventory delta push"| NGINX
    NGINX --> BE
    BE <-->|"Change Stream realtime"| MONGO
    BE <--> REDIS
    BE <--> MYSQL
    BE <--> S3
    BE -->|"Socket.io push"| WEB
    S3 -.->|"presigned URL"| WEB

    classDef external stroke-dasharray: 5 5,stroke:#888,color:#666
    class SSS external
```

## 다이어그램이 일부러 생략한 것

발표 1 슬라이드 분량을 고려해 의도적으로 뺀 컴포넌트.

- **Pushgateway / Prometheus / Grafana** — 모니터링 슬라이드가 따로 있으면 거기서 다룸. ([docker-compose.yml](../../docker-compose.yml) 의 pushgateway 서비스 참조, Grafana는 주석 처리됨)
- **Jenkins** — CI/CD. 배포 슬라이드 쪽으로.
- **Jetson 내부 ROS2 노드 5개** (`plotter_mqtt`, `plotter_motor`, `plotter_camera`, `plotter_ai_depth`, `plotter_section`) — "Jetson + Plotter" 한 박스로 추상화. 질문 들어오면 한 마디 정도로 답변.

## 멘트와 그림 매칭 확인

| 슬라이드 | 멘트 | 그림에서 보여야 할 것 |
|---|---|---|
| 1 | "분석 서버를 제외한 전체 인프라를 직접 설계" | SSS 점선(외부) |
| 2 | "YOLO 기반 접근 감지로 스캔 큐 자동 생성" | Camera → ADS → DCA 라인 |
| 3 | "MQTT 비동기 제어로 카메라 입력과 플로터 구동을 병렬 처리" | DCA ↔ MQ ↔ Jetson 양방향 |
| 4 | "OCR·바코드 결과에 따라 재시도 루프 분기" | DCA → SSS overview/retry, SSS → DCA next-action 점선 |
| 5 | "데이터 특성별 멀티 DB 전략과 Socket.io 실시간 Push" | Mongo Change Stream + Backend Socket.io 라벨 |
