# AURA 화면별 데이터 명세 (V1 / 11장 와이어프레임 기준)

> 이 문서는 `frontend/docs/screens_wireframe`의 11장 와이어프레임 이미지를 기준으로 작성된 V1 보존본입니다. v2 페이지 카탈로그(00 Auth, 09 Account Profile, 10 User Management, 11 Company Management 포함)와 4-role IA에 맞춘 백엔드 전달용 데이터 명세는 `frontend/docs/data_specification.md`에서 관리합니다.

## 1. 문서 목적

이 문서는 `frontend/docs/screens_wireframe`에 있는 현재 와이어프레임 화면을 기준으로, 프론트엔드가 백엔드에서 받아야 하는 데이터와 화면 간 이동에 필요한 식별자를 정리합니다.

기존 `V0/data_specification.md`가 초기 요구사항 전체를 넓게 정리한 문서라면, 이 문서는 V1 와이어프레임 11장 화면을 구현하기 위한 전달용 명세입니다.

## 2. 기준 화면 목록

| 번호 | 이미지 파일 | 화면 | 주요 사용자 |
|---:|---|---|---|
| 01 | `01_dashboard.png` | Dashboard | 현장 재고 관리자 / 재고 운영 관리자 |
| 02 | `02_inventory_sku_list.png` | SKU Inventory List | 현장 재고 관리자 / 재고 운영 관리자 |
| 03 | `03_inventory_sku_detail.png` | SKU Detail | 현장 재고 관리자 / 재고 운영 관리자 |
| 04 | `04_zone_overview_all_zones.png` | Zone Overview - All Zones | 현장 재고 관리자 / 재고 운영 관리자 |
| 05 | `05_zone_detail_zone_a.png` | Zone Detail - Selected Zone | 현장 재고 관리자 / 재고 운영 관리자 |
| 06 | `06_section_detail_sec1.png` | Section Detail | 현장 재고 관리자 / 재고 운영 관리자 |
| 07 | `07_validity_tracking.png` | Validity Tracking | 현장 재고 관리자 / 재고 운영 관리자 |
| 08 | `08_alert_list.png` | Alert List | 현장 재고 관리자 / 재고 운영 관리자 |
| 09 | `09_alert_settings.png` | Alert Settings | 현장 재고 관리자 / 재고 운영 관리자 |
| 10 | `10_operational_stats.png` | Operational Stats | 재고 운영 관리자 |
| 11 | `11_ai_monitoring_console.png` | AI Monitoring Console | AI / 시스템 모니터링 담당자 |

## 3. 공통 데이터 기준

### 3.1 Scope

모든 재고 업무 화면은 현재 사용자가 접근 가능한 범위 안에서 데이터를 조회합니다.

| 필드 | 타입 | 설명 |
|---|---|---|
| `customerId` | string | 고객사 ID. 예: DHL |
| `customerName` | string | 고객사명 |
| `regionId` | string | 지역 ID |
| `regionName` | string | 지역명. 예: Singapore |
| `warehouseId` | string | 창고 ID |
| `warehouseName` | string | 창고명. 예: Warehouse 1 |
| `zoneId` | string \| null | 선택된 Zone ID. 전체 조회일 경우 null 가능 |
| `zoneName` | string \| null | 선택된 Zone 이름. 예: Zone A |
| `sectionId` | string \| null | 선택된 Section ID |
| `sectionName` | string \| null | 선택된 Section 이름. 예: Sec-1 |

### 3.2 User

| 필드 | 타입 | 설명 |
|---|---|---|
| `userId` | string | 사용자 ID |
| `displayName` | string | 화면 표시 이름 |
| `role` | string | `field_inventory_manager`, `inventory_operations_manager`, `ai_monitoring_operator` |
| `assignedWarehouseIds` | string[] | 접근 가능한 창고 |
| `assignedZoneIds` | string[] | 접근 가능한 Zone |

### 3.3 Header Status

| 필드 | 타입 | 설명 |
|---|---|---|
| `lastFullScanAt` | string | 마지막 전체 스캔 시각. 예: `08:00` |
| `updatedAt` | string | 화면 데이터 갱신 시각. 예: `14:23` |
| `dataAsOf` | string | 데이터 기준 시각 |

### 3.4 상태값

| 구분 | 값 |
|---|---|
| 재고 상태 | `normal`, `below_target`, `low_stock`, `empty` |
| Alert 상태 | `pending`, `in_process`, `completed`, `cancelled` |
| Alert 우선순위 | `low`, `medium`, `high`, `critical` |
| 행동 이벤트 | `picking`, `placing`, `abnormal` |
| 장비 상태 | `online`, `offline`, `degraded`, `error` |

## 4. Dashboard

대시보드는 현재 선택된 Scope의 운영 상태를 요약하고, 각 상세 화면으로 이동하는 허브 역할을 합니다.

### 4.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 조회 조건 | `scope`, `period`, `comparisonRange` | 현재 선택된 범위와 비교 기준 |
| Inbound 카드 | `inbound.caseCount`, `inbound.unitQty`, `inbound.deltaRate` | 입고 건수/수량/이전 기간 대비 증감 |
| Outbound 카드 | `outbound.caseCount`, `outbound.unitQty`, `outbound.deltaRate` | 출고 건수/수량/이전 기간 대비 증감 |
| Validity 카드 | `validity.riskSkuCount`, `validity.baseDays`, `validity.deltaCount` | 유통기한 또는 사용 가능 기간 위험 품목 수 |
| Capacity 카드 | `capacity.belowTargetSkuCount`, `capacity.totalShortageQty`, `capacity.capacityCoverage` | Target Qty 대비 부족한 SKU 수, 총 부족 수량, 현재 재고 충족률 |
| Inbound/Outbound Top | `topInboundSkuList`, `topOutboundSkuList` | 입고/출고 상위 SKU 목록 |
| Validity Top List | `validityTopList` | 임박 품목 목록 |
| Stock Watchlist | `stockWatchlist` | 기준 재고 미달 또는 보충 검토가 필요한 SKU 목록 |

> 현재 와이어프레임의 `Capacity`는 물리적 최대 적재량 대비 사용률이 아니라, Target Qty 대비 현재 재고가 충분한지를 보여주는 운영 지표입니다. 내부 계산 필드는 `baselineQty`를 사용할 수 있지만, 화면과 백엔드 전달 문서에서는 `Target Qty`, `below target`, `shortageQty`, `capacityCoverage` 기준으로 설명합니다.

### 4.2 예시 응답

```json
{
  "scope": {
    "customerName": "DHL",
    "regionName": "Singapore",
    "warehouseName": "Warehouse 1",
    "zoneName": "Zone A"
  },
  "lastFullScanAt": "08:00",
  "updatedAt": "14:23",
  "period": "today",
  "comparisonRange": "yesterday_close",
  "inbound": {
    "caseCount": 247,
    "unitQty": 1832,
    "deltaRate": 12
  },
  "outbound": {
    "caseCount": 183,
    "unitQty": 904,
    "deltaRate": -3
  },
  "validity": {
    "riskSkuCount": 12,
    "baseDays": 30,
    "deltaCount": 3
  },
  "capacity": {
    "belowTargetSkuCount": 8,
    "totalShortageQty": 124,
    "capacityCoverage": 0.76
  },
  "topInboundSkuList": [
    {
      "skuId": "SKU-001",
      "displayName": "Aspirin",
      "unitQty": 412
    }
  ],
  "validityTopList": [
    {
      "skuId": "SKU-001",
      "displayName": "Aspirin 500mg",
      "zoneName": "A Zone",
      "sectionName": "Sec-1",
      "dDay": -3
    }
  ],
  "stockWatchlist": [
    {
      "skuId": "SKU-001",
      "displayName": "Aspirin 500mg",
      "shortageQty": 32,
      "reason": "below_target"
    }
  ]
}
```

### 4.3 이동

| 클릭 영역 | 이동 화면 | 필요한 파라미터 |
|---|---|---|
| Inbound / Outbound Top | SKU Inventory List | `scope`, `period`, `movementType` |
| Validity Top List | Validity Tracking | `scope`, `period`, `baseDays` |
| Stock Watchlist item | SKU Detail 또는 SKU List | `skuId`, `scope` |
| Zone 선택 | Zone Detail | `warehouseId`, `zoneId` |

## 5. SKU Inventory List

SKU 기준 재고 목록 화면입니다.

### 5.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 검색/필터 | `searchQuery`, `status`, `sortKey`, `page`, `pageSize` | 목록 조회 조건 |
| SKU 목록 | `skuId`, `displayName`, `currentQty`, `locationLabel`, `status` | 테이블에 표시되는 값 |
| 페이지네이션 | `totalCount`, `page`, `pageSize` | 목록 페이지 처리 |

### 5.2 목록 row 예시

```json
{
  "skuId": "SKU-001",
  "displayName": "Aspirin 500mg",
  "currentQty": 118,
  "locationLabel": "A Zone / Sec-1",
  "status": "below_target"
}
```

### 5.3 이동

| 클릭 영역 | 이동 화면 | 필요한 파라미터 |
|---|---|---|
| SKU row | SKU Detail | `skuId` |
| Request Refill | 요청 생성 또는 운영 관리자 검토 목록 | `selectedSkuIds` |

## 6. SKU Detail

특정 SKU의 현재 수량, 기준 재고 상태, 위치, 최근 이벤트, 수량 추이를 보여주는 화면입니다.

### 6.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| SKU 기본 | `skuId`, `displayName`, `category`, `supplier`, `uom` | SKU 자체의 상세 정보. 유통기한은 SKU 단일 필드가 아니라 Lot/Batch 단위 데이터에서 확인 |
| SKU Validity 요약 | `nearestExpiryDate`, `expiryRiskCount`, `d30Qty`, `d7Qty`, `validityItems[]` | 같은 SKU 안의 Lot/Batch별 유통기한 목록을 요약 |
| 현재 상태 | `currentQty`, `baselineQty`, `shortageQty`, `status`, `lastUpdatedAt` | 현재 재고 및 기준 재고 대비 상태 |
| 위치 | `warehouseId`, `zoneId`, `zoneName`, `sectionId`, `sectionName`, `locationLabel` | SKU가 배치된 위치 |
| 추이 그래프 | `period`, `qtySeries` | 일자별 수량 변화 |
| 재고 이벤트 | `eventId`, `eventType`, `occurredAt`, `qtyDelta`, `resultQty` | 최근 입고/출고/수량 변경 이력 |

### 6.2 예시 응답

```json
{
  "skuId": "SKU-001",
  "displayName": "Aspirin 500mg",
  "currentQty": 118,
  "baselineQty": 150,
  "shortageQty": 32,
  "status": "below_target",
  "locationLabel": "A Zone / Sec-1",
  "lastUpdatedAt": "14:20",
  "qtySeries": [
    {
      "date": "2026-04-24",
      "qty": 160
    },
    {
      "date": "2026-04-30",
      "qty": 118
    }
  ],
  "recentEvents": [
    {
      "eventId": "evt-001",
      "eventType": "pick",
      "occurredAt": "14:20",
      "qtyDelta": -12,
      "resultQty": 118
    }
  ]
}
```

## 7. Zone Overview - All Zones

`All Zones` 선택 시 여러 Zone의 상태를 한 번에 비교하는 화면입니다. 실제 물리 지도라기보다 Zone별 수량/위험 상태 요약 화면입니다.

### 7.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Zone 목록 | `zoneId`, `zoneName`, `sectionCount`, `status`, `belowTargetSkuCount`, `lowStockSectionCount` | Zone 카드 표시 정보 |
| Cross-Zone Watchlist | `zoneId`, `sectionId`, `skuId`, `displayName`, `issue`, `currentQty`, `status` | Zone 전체에서 주의할 SKU/Section 목록 |

### 7.2 Zone row 예시

```json
{
  "zoneId": "zone-a",
  "zoneName": "Zone A",
  "sectionCount": 8,
  "status": "attention_needed",
  "belowTargetSkuCount": 3
}
```

### 7.3 이동

| 클릭 영역 | 이동 화면 | 필요한 파라미터 |
|---|---|---|
| Zone card | Zone Detail | `zoneId` |
| Watchlist row | Section Detail 또는 SKU Detail | `zoneId`, `sectionId`, `skuId` |

## 8. Zone Detail - Selected Zone

특정 Zone 안의 Section 상태를 보여주는 화면입니다. Section이 현재 최소 공간 단위입니다.

### 8.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Zone 기본 | `zoneId`, `zoneName`, `warehouseId`, `updatedAt` | Zone 헤더 정보 |
| Section Layout | `sectionId`, `sectionName`, `x`, `y`, `width`, `height`, `status` | 2D Section 배치 정보 |
| Section 요약 | `mainSkuId`, `mainSkuName`, `currentQty`, `baselineQty`, `skuCount` | Section 카드 또는 우측 패널 표시 정보 |
| 최근 이벤트 | `eventId`, `eventType`, `occurredAt`, `skuId`, `displayName`, `qtyDelta`, `snapshotUrl` | 하단 Recent Section Events |

### 8.2 Section 예시

```json
{
  "sectionId": "sec-1",
  "sectionName": "Sec-1",
  "x": 0,
  "y": 0,
  "width": 1,
  "height": 1,
  "status": "below_target",
  "mainSkuId": "SKU-001",
  "mainSkuName": "Aspirin 500mg",
  "currentQty": 118,
  "baselineQty": 150
}
```

### 8.3 이동

| 클릭 영역 | 이동 화면 | 필요한 파라미터 |
|---|---|---|
| Section card | Section Detail | `zoneId`, `sectionId` |
| View snapshot | 이벤트 snapshot 상세 | `eventId`, `snapshotUrl` |

## 9. Section Detail

선택한 Section의 상세 정보 화면입니다. Section 내부의 실제 내부 칸 좌표는 제공되지 않으므로, 내부 시각화는 실제 위치가 아니라 수량 시각화로만 사용합니다.

### 9.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Section 기본 | `sectionId`, `sectionName`, `zoneId`, `zoneName`, `warehouseId`, `status`, `lastUpdatedAt` | Section 헤더 및 정보 패널 |
| 수량 상태 | `currentQty`, `baselineQty`, `shortageQty`, `mainSkuId`, `mainSkuName` | 상단 요약 카드 |
| Section SKU List | `skuId`, `displayName`, `currentQty`, `status` | Section 안에 있는 SKU 목록 |
| Related Alerts | `alertId`, `alertType`, `description`, `priority`, `status` | 관련 알림 |
| Recent Events | `eventId`, `eventType`, `occurredAt`, `skuId`, `qtyDelta`, `snapshotUrl` | 이벤트 목록 |

### 9.2 주의

```text
Section 내부 수량 시각화 = Quantity visualization only
```

현재 데이터로는 Section 내부의 실제 상품 좌표를 알 수 없습니다. 따라서 Section 안에서 상품이 어느 칸에 있는지 실제 위치처럼 표현하지 않습니다.

## 10. Validity Tracking

유통기한 또는 사용 가능 기간 위험 품목을 추적하는 화면입니다.

### 10.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Validity 목록 | `skuId`, `lotId`, `batchId`, `displayName`, `expiryDate`, `dDay`, `currentQty`, `zoneId`, `sectionId`, `status` | SKU + Lot/Batch 기준 유통기한 임박 목록 |
| Batch / Lot 정보 | `skuId`, `lotId`, `batchId`, `receivedAt`, `expiryDate`, `currentQty` | 같은 SKU 안에서 유통기한이 다른 재고 묶음 |
| 필터 | `baseDays`, `status`, `zoneId`, `searchQuery` | 조회 조건 |
| 판독 후보 | `imageId`, `originalImageUrl`, `detectedText`, `detectedSku`, `detectedQty` | 추후 OCR 결과가 확정되면 사용 |
| 분석 서버 응답 | `scan_id`, `mode`, `next_action`, `next_action_mm`, `reason`, `target_slot_id`, `read_success_count`, `read_fail_count` | 현재 업체 응답 기준 확정 가능한 값 |

### 10.2 분석 서버 응답 예시

```json
{
  "scan_id": 101,
  "mode": "overview",
  "next_action": "MOVE_LEFT",
  "next_action_mm": 80,
  "reason": "retry_target_is_on_left_side",
  "target_slot_id": 2,
  "read_success_count": 7,
  "read_fail_count": 1
}
```

### 10.3 주의

현재 확정된 응답만으로는 SKU ID, 유통기한 텍스트, 수량 판독값이 직접 내려온다고 볼 수 없습니다. 해당 값은 분석 서버가 별도 필드로 제공하기로 확정된 뒤 화면에 연결합니다.

## 11. Alert List

사용자의 확인 또는 조치가 필요한 이벤트를 모아 보는 화면입니다.

### 11.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Alert 요약 | `pendingCount`, `inProcessCount`, `completedCount`, `criticalCount` | 상단 상태 요약 |
| Alert 목록 | `alertId`, `alertType`, `description`, `locationLabel`, `status`, `priority`, `createdAt` | 테이블 표시 정보 |
| 관련 데이터 | `skuId`, `zoneId`, `sectionId`, `eventId`, `snapshotUrl` | 상세 이동 및 근거 이미지 연결 |

### 11.2 Alert Type

| 값 | 설명 |
|---|---|
| `stock_shortage` | 기준 재고 미달 |
| `validity_risk` | 유통기한/사용 가능 기간 위험 |
| `device_issue` | 장비 이상 |
| `abnormal_access` | 비정상 접근 또는 이상 행동 |

### 11.3 Alert row 예시

```json
{
  "alertId": "alert-001",
  "alertType": "stock_shortage",
  "description": "Aspirin 500mg is 32 units below target",
  "locationLabel": "A Zone / Sec-1",
  "status": "pending",
  "priority": "high",
  "createdAt": "10:42 AM",
  "skuId": "SKU-001",
  "zoneId": "zone-a",
  "sectionId": "sec-1"
}
```

## 12. Alert Settings

SKU별 기준 재고와 Alert Rule on/off를 관리하는 화면입니다.

### 12.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Stock Thresholds | `skuId`, `displayName`, `currentQty`, `baselineQty`, `alertWhen` | 좌측 기준 재고 설정 테이블 |
| Validity Rule | `enabled`, `warningThresholdDay`, `criticalThresholdDay` | 유통기한 위험 기준 |
| Device Rule | `enabled`, `heartbeatTimeoutSec`, `streamTimeoutSec`, `collectionDelayMin` | 장비 이상 기준 |
| Abnormal Access Rule | `enabled`, `detectionRule`, `actionRequired` | 이상 행동/비정상 접근 기준 |
| 저장 정보 | `updatedBy`, `updatedAt` | 설정 변경 정보 |

### 12.2 주의

`baselineQty`는 최소 기준 재고입니다. 물리적 최대 적재량이나 공간 Capacity가 아닙니다.

## 13. Operational Stats

재고 운영 관리자가 전체 Scope의 운영 판단을 위해 사용하는 화면입니다.

### 13.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Scope/Period | `scope`, `period`, `comparisonRange` | 조회 조건 |
| KPI Cards | `inboundTop`, `outboundTop`, `shortageCandidates`, `fieldRequests` | 상단 요약 카드 |
| Trend Chart | `periodBuckets`, `inboundSeries`, `outboundSeries` | 입출고 추이 |
| Shortage Top 3 | `skuId`, `displayName`, `shortageQty`, `severity` | 부족 상위 품목 |
| Field Requests | `requestId`, `title`, `requestedBy`, `status`, `priority` | 현장 요청 목록 |
| Decision Candidates | `skuId`, `signal`, `evidence`, `suggestedAction`, `status` | 운영 판단 후보 |

### 13.2 예시

```json
{
  "shortageCandidates": {
    "skuCount": 8,
    "totalShortageQty": 124
  },
  "fieldRequests": {
    "pendingCount": 3,
    "urgentCount": 1
  },
  "decisionCandidates": [
    {
      "skuId": "SKU-001",
      "displayName": "Aspirin 500mg",
      "signal": "repeated_shortage",
      "evidence": "3 shortages in 7 days",
      "suggestedAction": "review_refill",
      "status": "pending"
    }
  ]
}
```

### 13.3 주의

발주 API 호출은 현재 화면에서 바로 확정하지 않습니다. `Request Refill`, `Generate Report` 등은 이후 연동을 위한 액션 진입점으로 둡니다.

## 14. AI Monitoring Console

재고 관리자 화면과 분리된 AI / 시스템 모니터링 담당자용 콘솔입니다.

### 14.1 필요 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Camera Status | `cameraId`, `cameraName`, `zoneId`, `sectionId`, `streamStatus`, `lastHeartbeat` | 카메라 연결 상태 |
| Scan Progress | `scan_id`, `mode`, `scan_status`, `target_slot_id`, `read_success_count`, `read_fail_count` | 스캔 진행 상태 |
| Plotter Position | `x_mm`, `y_mm`, `z_mm`, `positionType`, `currentSectionId` | 플로터 현재 위치 |
| Next Action | `next_action`, `next_action_mm`, `reason` | 분석 서버가 반환한 다음 이동 지시 |
| Performance | `fps`, `latencyMs`, `measuredAt` | 처리 성능 |
| Device Telemetry | `deviceId`, `cpuUsage`, `cpuTemp`, `memoryUsage`, `errorCode` | 장비 상태 |
| Logs | `logId`, `timestamp`, `category`, `message`, `severity` | 시스템 로그 |

### 14.2 Motion Event 후보

모션 인식 팀에서 이벤트를 반환할 경우, 재고 업무 화면에서는 아래 필드가 있으면 Alert 또는 Zone Detail 이벤트로 연결할 수 있습니다.

```json
{
  "event_id": "evt-001",
  "event_type": "motion",
  "occurred_at": "2026-05-01T14:20:00",
  "camera_id": "oakd-a-01",
  "zone_id": "zone-a",
  "section_id": "sec-1",
  "detected_action": "picking",
  "confidence": 0.87,
  "snapshot_url": "/images/events/evt-001.jpg",
  "action_required": false
}
```

| 필드 | 설명 |
|---|---|
| `event_id` | 감지 이벤트 ID |
| `event_type` | 이벤트 분류. 예: `motion` |
| `occurred_at` | 이벤트 발생 시각 |
| `camera_id` | 감지한 카메라 |
| `zone_id` | 발생 Zone |
| `section_id` | 발생 Section |
| `detected_action` | 감지 행동. `picking`, `placing`, `abnormal` |
| `confidence` | 모델 판단 신뢰도 |
| `snapshot_url` | 이벤트 근거 이미지 |
| `action_required` | 사람이 확인/처리해야 하는지 여부. true면 Alert 후보 |

## 15. 우선 필요한 API 후보

실제 엔드포인트 이름은 백엔드 설계에 맞춰 조정할 수 있습니다.

| 화면 | API 후보 | 설명 |
|---|---|---|
| Dashboard | `GET /dashboard/summary` | 대시보드 카드와 하단 리스트 |
| SKU List | `GET /inventory/skus` | SKU 목록 |
| SKU Detail | `GET /inventory/skus/{skuId}` | SKU 상세 |
| Zone Overview | `GET /inventory/zones` | Zone 전체 보기 |
| Zone Detail | `GET /inventory/zones/{zoneId}` | 특정 Zone Section Layout |
| Section Detail | `GET /inventory/sections/{sectionId}` | Section 상세 |
| Validity | `GET /validity/items` | 유통기한/Validity 목록 |
| Alerts | `GET /alerts` | Alert 목록 |
| Alert Settings | `GET /alert-settings`, `PUT /alert-settings` | 알림 기준 조회/수정 |
| Operational Stats | `GET /operational-stats` | 운영 분석 |
| AI Console | `GET /ai-monitoring/status` | AI/장비 상태 |
| Logs | `GET /system-logs` | 시스템 로그 |

## 16. 아직 확정이 필요한 데이터

| 항목 | 현재 상태 | 결정 필요 |
|---|---|---|
| Capacity | 물리적 최대 적재량이 아니라 Target Qty 대비 현재 재고 상태로 정의됨 | `metric_definitions.md`의 Capacity/Target Qty 기준을 우선 적용 |
| OCR 결과 | 분석 서버 응답에 SKU/날짜/수량 텍스트가 아직 없음 | 별도 판독 결과 필드 제공 여부 확인 |
| Section 내부 위치 | Section이 최소 단위이며 내부 좌표 없음 | 내부 상품 위치처럼 표현하지 않음 |
| Motion Event | 필요한 필드 후보는 정리됨 | 모션 팀 반환 형식 확정 필요 |
| 발주 API | 화면에는 버튼/진입점 존재 | 실제 주문 API 연동 여부는 추후 결정 |

## 17. 문서 역할 정리

이 문서는 현재 `screens_wireframe` 기준으로 프론트엔드가 백엔드에 요청해야 하는 데이터와 API 후보를 정리한 전달용 명세입니다.

- `page_data_requirements.md`: 내부 설계용 페이지별 데이터 필드 후보와 Mock/API 기준
- `data_specification.md`: 현재 wireframe 기준 백엔드 전달용 데이터/API 후보 명세
- `wireframe_data_specification.md`: 화면별 UI 요소, drill-down 흐름, 데이터 의미 설명
- `metric_definitions.md`: Capacity, Target Qty, 상태값, 알림 기준

