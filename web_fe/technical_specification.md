# AI 비전 재고 관리 시스템 기술 설계서 (V1.2)

본 문서는 원천 데이터와 집계 지표(KPI) 간의 관계를 명확히 하고, 통계 이력 관리를 위한 집계 테이블을 추가한 설계서입니다.

## 1. 데이터베이스 모델 (ERD)

```mermaid
erDiagram
    ZONE ||--o{ SECTION : contains
    SECTION ||--o{ INVENTORY : "current state"
    SKU ||--o{ INVENTORY : "product type"
    SKU ||--o{ EXPIRY : "batch management"
    SECTION ||--o{ EXPIRY : "located in"
    
    EVENT ||--o{ EVENT_DETAIL : "includes"
    SKU ||--o{ EVENT_DETAIL : "affected product"
    ZONE ||--o{ EVENT : "occurred in"
    SECTION ||--o{ EVENT : "triggered at"
    USER ||--o{ EVENT : "identified by"
    
    TASK_QUEUE ||--|| EVENT : "triggers"
    ZONE ||--o{ TASK_QUEUE : "target"
    
    DAILY_STATS }o--|| ZONE : "summarizes"

    ZONE {
        string id PK
        string name
        string description
    }

    SECTION {
        string id PK
        string zone_id FK
        string name
        string shelf_level
        json roi_coords
    }

    SKU {
        string id PK
        string name
        string category
        int safe_qty
        string storage_condition
    }

    INVENTORY {
        string id PK
        string sku_id FK
        string section_id FK
        int current_qty
        datetime last_updated
    }

    EXPIRY {
        string id PK
        string sku_id FK
        string section_id FK
        string batch_no
        date expiry_date
        string status "NORMAL | EXPIRING | EXPIRED | QUARANTINED"
        boolean is_blocked
    }

    EVENT {
        string id PK
        string zone_id FK
        string section_id FK
        string worker_id FK "Optional: identified by RFID/AI"
        string type "PICKING | REFILL | CHECK"
        string before_img_url
        string after_img_url
        datetime timestamp
        boolean is_processed "Used for pendingReview"
    }

    TASK_QUEUE {
        string id PK
        string zone_id FK
        string type "PATROL | EVENT_TRIGGERED"
        string status "PENDING | IN_PROGRESS | COMPLETED | FAILED"
        datetime created_at
        datetime started_at
    }

    DAILY_STATS {
        date target_date PK
        string zone_id FK
        int total_pickings
        int compliant_pickings
        float avg_accuracy
        int total_out_of_stock
        int total_events
    }

    EVENT_DETAIL {
        string id PK
        string event_id FK
        string sku_id FK
        int qty_before
        int qty_after
        float confidence
    }
```

---

## 2. 주요 지표 산출 로직 (Metrics)

> **주의:** 실시간 지표는 API 요청 시 계산(On-the-fly)하여 반환하며, 과거 추이 데이터는 `DAILY_STATS` 테이블에 배치(Batch) 작업으로 집계하여 저장합니다.

| 지표명 | 계산 공식 (Formula) | 데이터 소스 |
|---|---|---|
| **재고 정확도 (Accuracy)** | `(AI 판독 일치 건수 / 전체 대조 건수) × 100` | `INVENTORY` vs `EVENT_DETAIL` |
| **FEFO 준수율** | `(선입선출 준수 출고 건 / 전체 출고 건) × 100` | `EVENT` (PICKING) & `EXPIRY` |
| **금월 소모량** | `SUM(EVENT_DETAIL.qty_before - qty_after)` (단, PICKING 건만) | `EVENT` & `EVENT_DETAIL` |
| **부족 수량** | `MAX(0, SKU.safe_qty - INVENTORY.current_qty)` | `SKU` & `INVENTORY` |
| **재고 소진 예측** | `현재 재고 / 일평균 소모량` (최근 30일 데이터 기준) | `INVENTORY` & `EVENT_DETAIL` |

---

## 3. 주요 API 규격 정의

### 3.1 재고 관련 (Inventory)
- **`GET /api/inventory/summary`**: 대시보드 상단 KPI용 요약 데이터
- **`GET /api/inventory/list`**: 통합 재고 관리 테이블 데이터 (필터: zone, section, status)
- **`POST /api/inventory/adjust`**: 수동 재고 보정
    - Payload: `{ sku_id, section_id, new_qty, reason, admin_id }`

### 3.2 이벤트 관련 (Events)
- **`GET /api/events/recent`**: 최근 발생한 이벤트 및 스냅샷 비교용 데이터
    - Response: `[{ event_id, type, before_img, after_img, diff: [{ sku_name, from, to }], timestamp }]`
- **`GET /api/events/logs`**: 시스템 전체 로그 조회

### 3.3 유통기한 관련 (Expiry)
- **`GET /api/expiry/tracking`**: 유통기한 임박 및 FEFO 현황 조회
- **`PATCH /api/expiry/review`**: 저신뢰 OCR 결과 수동 컨펌 (pendingReview 처리)

### 3.4 모니터링 관련 (Monitoring)
- **`GET /api/monitoring/telemetry`**: 하드웨어 상태 (CPU, Temp, FPS) 실시간 스트림

---

## 4. 실시간 데이터 흐름 (Data Flow)
1. **Trigger:** 고정 카메라가 사람의 Zone 이탈 감지.
2. **Action:** MQTT를 통해 플로터 이동 → OAK-D 카메라 촬영 → PC 서버 전송.
3. **Inference:** AI 모델이 Before/After 이미지 분석 및 OCR 수행.
4. **Update:** DB(`EVENT`, `EVENT_DETAIL`, `INVENTORY`) 갱신.
5. **Push:** Socket.io를 통해 프론트엔드 대시보드에 실시간 알림 및 차트 업데이트.
