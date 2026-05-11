# AI 비전 재고 관리 시스템 기술 설계서 (V1.5)

본 문서는 프론트엔드 각 페이지의 모든 UI 요소에 대한 데이터 출처 및 산출 로직을 정의한 최종 매핑 가이드입니다.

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
    
    ZONE ||--o{ HARDWARE_METRIC : "monitored by"
    ZONE ||--o{ WORKER_MOTION_LOG : "monitors"
    ZONE ||--o{ ANOMALY_LOG : "reports"
    SYSTEM_LOG }o--|| ZONE : "references"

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
        float confidence "AI OCR confidence"
        string ocr_img_url "Verification image"
        string status "NORMAL | EXPIRING | EXPIRED | PENDING"
    }

    EVENT {
        string id PK
        string zone_id FK
        string section_id FK
        string worker_id FK
        string type "PICKING | REFILL | CHECK"
        string before_img_url
        string after_img_url
        datetime timestamp
        boolean is_processed
    }

    EVENT_DETAIL {
        string id PK
        string event_id FK
        string sku_id FK
        int qty_before
        int qty_after
        float confidence
    }

    HARDWARE_METRIC {
        string id PK
        string zone_id FK
        float cpu_temp
        float cpu_usage
        float fps
        json sensor_status "List of connected sensors"
        datetime timestamp
    }

    WORKER_MOTION_LOG {
        string id PK
        string zone_id FK
        json pose_keypoints "Skeleton data"
        string direction "Worker facing direction"
        datetime timestamp
    }

    ANOMALY_LOG {
        string id PK
        string zone_id FK
        string type "UNAUTHORIZED | FALLING | STRAYING"
        string severity "WARN | CRITICAL"
        string message
        datetime timestamp
    }

    SYSTEM_LOG {
        string id PK
        string zone_id FK "Optional"
        string category "STOCK | AI | HW | SYS"
        string event_name
        string message
        string severity "INFO | WARN | ERROR"
        datetime timestamp
    }

    DAILY_STATS {
        date target_date PK
        string zone_id FK
        int total_events
        float avg_accuracy
        float fefo_compliance_rate
        int under_stock_alerts
        float avg_dwell_time_ms
    }

    TASK_QUEUE {
        string id PK
        string zone_id FK
        string type "PATROL | EVENT_TRIGGERED"
        string status "PENDING | IN_PROGRESS | COMPLETED | FAILED"
        datetime created_at
    }
```


---

## 2. 페이지별 상세 데이터 매핑 가이드

### 2.1 메인 대시보드 (Dashboard)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **전체 재고 정확도** | [집계] | `EVENT`, `EVENT_DETAIL`, `INVENTORY` | `(AI 판독값 == 시스템 재고 건수) / 전체 체크 건수 * 100` |
| **FEFO 준수율** | [집계] | `EVENT`, `EXPIRY` | `(최선입 배치를 먼저 출고한 건수) / 전체 출고 건수 * 100` |
| **유통기한 임박 건수** | [집계] | `EXPIRY` | `COUNT(*)` WHERE `expiry_date` BETWEEN `오늘` AND `오늘 + 30일` |
| **금일 접근 이벤트** | [집계] | `EVENT` | `COUNT(*)` WHERE `timestamp` IS `TODAY` |
| **구역별 이벤트 건수** | [집계] | `EVENT` | `COUNT(*)` GROUP BY `zone_id` (Active/Normal 상태 포함) |
| **최근 알림 (Alerts)** | [직접] | `ANOMALY_LOG` | `ORDER BY timestamp DESC LIMIT 5` (메시지, 시간 표시) |
| **이벤트 분석 (Before/After)** | [직접] | `EVENT`, `EVENT_DETAIL` | `before_img_url`, `after_img_url`, `qty_before`, `qty_after` 로드 |

### 2.2 통합 재고 관리 (Inventory)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **SKU / 품목명** | [직접] | `SKU` | `id`, `name` |
| **구역 / 섹션** | [직접] | `SECTION` | `zone_id`, `name` (예: A Zone / SEC-1) |
| **현재 재고량** | [직접] | `INVENTORY` | `current_qty` |
| **부족 수량 (Shortage)** | [계산] | `SKU`, `INVENTORY` | `MAX(0, SKU.safe_qty - INVENTORY.current_qty)` |
| **월간 소모량** | [집계] | `EVENT_DETAIL` | 최근 30일간 `SUM(qty_before - qty_after)` (PICKING 건) |
| **변동 트렌드** | [집계] | `EVENT_DETAIL` | 최근 7일 소모량 vs 이전 7일 소모량 비교 (상승/하락 아이콘) |
| **최근 업데이트 시간** | [직접] | `INVENTORY` | `last_updated` |
| **재고 상태 (Status)** | [계산] | `INVENTORY` | `current_qty` < `safe_qty` 인 경우 'SHORTAGE', 아니면 'NORMAL' |

### 2.3 작업자 모션 분석 (Motion Analysis)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **Shelf Interactions** | [집계] | `WORKER_LOG` | `COUNT(*)` WHERE `action = 'REACH'` |
| **Anomalies Detected** | [집계] | `ANOMALY_LOG` | 금일 발생한 전체 `ANOMALY_LOG` 레코드 수 |
| **Avg. Dwell Time** | [집계] | `WORKER_LOG` | `AVG(duration_sec)` WHERE `action = 'STAY'` |
| **Unauthorized Access** | [집계] | `ANOMALY_LOG` | `COUNT(*)` WHERE `type = 'UNAUTHORIZED'` |
| **실시간 포즈/모션 로그** | [직접] | `WORKER_LOG` | `ORDER BY timestamp DESC` 최신 2~3건 (작업자 ID, 액션 포함) |
| **최근 이상행동 리스트** | [직접] | `ANOMALY_LOG` | `timestamp`, `type`, `zone_id`, `status` 테이블 출력 |
| **Hotmap (히트맵)** | [집계] | `WORKER_LOG` | `COUNT(*)` GROUP BY `section_id` (빈도수에 따른 색상 농도 조절) |
| **체류 시간 분포 곡선** | [집계] | `WORKER_LOG` | `duration_sec` 데이터를 활용한 Histogram/Bell Curve 시각화 |

### 2.4 유통기한 관리 (Expiry Tracking)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **배치 번호** | [직접] | `EXPIRY` | `batch_no` |
| **유통기한 날짜** | [직접] | `EXPIRY` | `expiry_date` |
| **D-Day** | [계산] | `EXPIRY` | `expiry_date - 현재날짜` (일수 계산) |
| **격리/차단 상태** | [직접] | `EXPIRY` | `is_blocked` (True면 'Blocked', False면 'Normal') |

### 2.5 시스템 모니터링 및 로그 (System Logs)
- **하드웨어 텔레메트리:** [DB 직접 참조] `HardwareMetric`의 `cpu`, `temp`, `fps` 등
- **시스템 로그 전체:** [DB 직접 참조] `EVENT` 및 `WORKER_LOG`의 모든 필드를 시간 역순 출력

### 2.6 종합 운영 통계 (Comprehensive Stats)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **AI 판독 정확도** | [집계] | `DAILY_STATS` | 전체 AI 판독 시도 중 정답 비율 (과거 이력 기반) |
| **재고 정확도** | [집계] | `DAILY_STATS` | 전수 조사 시 장부와 실물이 일치한 비율 |
| **시스템 지연 시간** | [직접] | `HardwareMetric` | 하드웨어로부터 수신되는 최신 `latency` 값 |
| **시간별/일별 추이** | [집계] | `DAILY_STATS` | 선택된 기간(일/주)의 지표를 시계열로 렌더링 |
| **창고 히트맵 (Density)** | [집계] | `WORKER_LOG` | `COUNT(user_id) GROUP BY zone_id` 로 밀집도 산출 |
| **운영 이상 징후 테이블** | [직접] | `ANOMALY_LOG` | `type`, `status` 필드를 통해 운영 장애/지연 요소 요약 |

### 2.7 KPI 및 효율 분석 (KPI Analysis)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **운영 효율성 (Efficiency)** | [계산] | `TASK_QUEUE` | `총 작업 건수 / 총 소요 시간` 기반 효율 수치화 |
| **ROI (수동 vs AI)** | [비교] | `DAILY_STATS`, `ManualStat` | 기존 수동 운영 데이터(Mock)와 현재 성과 지표 비교 |
| **보충 누락률** | [계산] | `EVENT` | 재고 부족 알림 후 보충이 이루어지지 않은 비율 |
| **정확도 트렌드 (Trend)** | [집계] | `DAILY_STATS` | 목표치(Target) 대비 현재 정확도 달성률 및 추이 |

### 2.8 AI 분석 및 로그 (AI Analysis & Logs)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **GPU / VRAM 상태** | [직접] | `HardwareMetric` | AI 서버의 `gpu_usage`, `vram_allocated` 값 표시 |
| **Edge 단말 상태** | [직접] | `HardwareMetric` | 엣지 장비의 `cpu_load`, `agent_version` |
| **네트워크 레이턴시** | [직접] | `HardwareMetric` | `network_latency` (ms) 및 활성 토픽 수 |
| **알고리즘별 소요 시간** | [직접] | `HardwareMetric` | `yolo_time`, `ocr_time` 등 개별 모델 추론 시간 |
| **OCR 인식 스냅샷** | [직접] | `EVENT_DETAIL`, `AI_LOG` | `confidence` 값과 함께 인식된 텍스트 이미지 로드 |
| **AI 성능 로그** | [직접] | `AI_LOG` | AI 처리 이력 (시간, 카테고리, 이벤트 내용, 영향도) |

### 2.9 구역 상세 모니터링 (Area Detail)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **실시간 카메라 피드** | [직접] | `StreamingServer` | 구역 내 RGB 카메라 및 플로터 장착 OAK-D 카메라 영상 |
| **구역 스캔 대기열** | [직접] | `TASK_QUEUE` | 해당 구역(`zone_id`)에 할당된 현재/예약 작업 리스트 |
| **엣지 장비 하드웨어** | [직접] | `HardwareMetric` | 구역별 컨트롤러의 `temperature`, `cpu_usage`, `fps` |
| **센서 연결 상태** | [직접] | `HardwareMetric` | 각종 센서(RFID, Lidar 등)의 `status` 정보 |

### 2.10 유통기한 전체 리스트 (Expiry List)
| UI 요소 | 데이터 성격 | 소스 테이블 및 필드 | 산출 로직 / 설명 |
|---|---|---|---|
| **상태별 집계 버튼** | [집계] | `EXPIRY` | `status` (All/Expiring/Pending)별 레코드 수 카운트 |
| **품목 및 배정 정보** | [직접] | `SKU`, `EXPIRY` | `name`, `id`, `batch_no` |
| **판독 신뢰도** | [직접] | `AI_LOG` | AI가 유통기한을 인식할 때 산출한 `confidence` (%) |
| **검토 대기 상태** | [직접] | `EXPIRY` | `status = 'PENDING'` (AI 판독값의 관리자 최종 승인 대기) |

---
