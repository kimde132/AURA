# MongoDB 컬렉션 설계

> 문서 유형: 내부 개발용
> 연관 문서: 02_시스템_아키텍처.md, 03_기능_명세.md, 06_api_명세.md (작성 예정)
> DB 구분: Event Store (MongoDB) — 실시간 이벤트, Change Stream, 비정형 데이터

---

## 설계 원칙

MongoDB와 MySQL의 역할 분리 기준은 다음과 같다.

- **MongoDB**: 실시간 이벤트, 쓰기 빈도가 높은 데이터, Change Stream이 필요한 데이터
- **MySQL**: SKU 마스터, Zone/Section/Slot 위치 정보, 집계·이력, 정형 데이터
- **Redis**: Zone 상태 캐시, 중복 이벤트 방지 키, JWT 세션

---

## 컬렉션 목록

| # | 컬렉션명 | 설명 | 연관 기능 |
|---|---|---|---|
| 1 | `inventory_events` | 입출고(피킹/보충) 이벤트 | F-011, F-012, F-015, F-016 |
| 2 | `batches` | 슬롯별 배치 현황 (SKU·유통기한·수량) | F-001, F-009, F-029, F-030 |
| 3 | `scan_sessions` | 스캔 세션 단위 기록 | F-028 |
| 4 | `scan_items` | 스캔 중 감지된 상품 단위 결과 | F-028, F-033 |
| 5 | `alerts` | 알림 이벤트 | F-003, F-004, F-007, F-013 |
| 6 | `scan_logs` | 바코드 인식 최종 실패 로그 | F-033, F-034 |
| 7 | `motion_logs` | 모션 감지 실패·오탐 로그 | F-035 |
| 8 | `zone_access_events` | Zone 진입·이탈 이벤트 | F-017, F-026 |
| 9 | `detection_metrics` | AI 탐지·바코드 정확도·FPS·Latency 수치 집계 | F-034, F-035, F-036 |

> `scan_logs`와 `motion_logs`는 실패 케이스 상세 기록용이다.
> `detection_metrics`는 수치 집계용으로 Prometheus + Grafana와 연계한다.

---

## 컬렉션 상세

---

### 1. `inventory_events`

입출고(피킹/보충) 이벤트를 기록한다. Change Stream을 통해 Web Dashboard에 실시간 Push된다.

**연관 기능**: F-011(재고 변화 시각화), F-012(재고 변화 이력 조회), F-015(재고 소모량 집계), F-016(출고 빈도 분석)

```json
{
  "_id": "ObjectId",
  "event_id": "evt_20260501_001",
  "site_id": "site_001",
  "event_type": "picking",
  "zone_id": "zone_A",
  "section_id": "sec_A1",
  "slot_id": "A-3",
  "sku_id": "SKU-001",
  "scan_id": 101,
  "before_qty": 8,
  "after_qty": 5,
  "delta_qty": -3,
  "batches_affected": [
    {
      "batch_id": "batch_001",
      "expiry_date": "2026-06-01",
      "qty_before": 5,
      "qty_after": 2,
      "delta": -3
    }
  ],
  "fefo_compliant": true,
  "confidence": 0.94,
  "image_before_url": "s3://bucket/before.jpg",
  "image_after_url": "s3://bucket/after.jpg",
  "detected_by": "system",
  "created_at": "ISODate"
}
```

**event_type 목록**

| 값 | 설명 |
|---|---|
| `picking` | 출고 (수량 감소) |
| `replenishment` | 입고 (수량 증가) |

**인덱스**
```
{ site_id: 1, created_at: -1 }
{ sku_id: 1, created_at: -1 }
{ slot_id: 1, created_at: -1 }
{ event_type: 1, created_at: -1 }
```

---

### 2. `batches`

슬롯별 배치 현황을 관리한다. 현재 재고 상태를 나타내는 핵심 컬렉션이다. Change Stream을 통해 재고 현황 대시보드에 실시간 반영된다.

**연관 기능**: F-001(유통기한 결과 조회), F-009(재고 현황 대시보드), F-029(입고·출고 행동 판단), F-030(FEFO 준수 여부 판별)

```json
{
  "_id": "ObjectId",
  "site_id": "site_001",
  "zone_id": "zone_A",
  "section_id": "sec_A1",
  "slot_id": "A-3",
  "sku_id": "SKU-001",
  "batches": [
    {
      "batch_id": "batch_001",
      "expiry_date": "2026-06-01",
      "qty": 5,
      "registered_at": "ISODate",
      "source": "system"
    },
    {
      "batch_id": "batch_002",
      "expiry_date": "2026-07-15",
      "qty": 8,
      "registered_at": "ISODate",
      "source": "system"
    }
  ],
  "total_qty": 13,
  "fefo_status": "compliant",
  "last_scanned_at": "ISODate",
  "last_updated_at": "ISODate",
  "created_at": "ISODate"
}
```

> `batches` 배열은 항상 `expiry_date` 오름차순으로 정렬하여 저장한다. 가장 앞의 배치가 FEFO 기준 최우선 출고 대상이다.

**source 목록**

| 값 | 설명 |
|---|---|
| `system` | AI 자동 인식 |
| `manual` | 관리자 수동 등록 (F-014) |

**fefo_status 목록**

| 값 | 설명 |
|---|---|
| `compliant` | FEFO 준수 |
| `violated` | FEFO 위반 감지 |
| `unknown` | 마지막 스캔 confidence 낮아 판별 불가 |

**인덱스**
```
{ site_id: 1, slot_id: 1 }          // unique
{ site_id: 1, sku_id: 1 }
{ "batches.expiry_date": 1 }
{ fefo_status: 1 }
```

---

### 3. `scan_sessions`

스캔 1회 단위 기록이다. SECTION_FINISH 수신 시 생성된다.

**연관 기능**: F-028(재고 변화 산출)

```json
{
  "_id": "ObjectId",
  "scan_id": 101,
  "site_id": "site_001",
  "section_id": "sec_A1",
  "zone_id": "zone_A",
  "status": "FINISHED",
  "section_total_quantity": 36,
  "identified_quantity": 34,
  "unknown_quantity": 2,
  "read_success_count": 34,
  "read_fail_count": 2,
  "started_at": "ISODate",
  "finished_at": "ISODate",
  "created_at": "ISODate"
}
```

**status 목록**

| 값 | 설명 |
|---|---|
| `RUNNING` | 스캔 진행 중 |
| `FINISHED` | 스캔 완료 (SECTION_FINISH 수신) |
| `FAILED` | 스캔 실패 |

**인덱스**
```
{ site_id: 1, section_id: 1, created_at: -1 }
{ scan_id: 1 }                                  // unique
{ status: 1, created_at: -1 }
```

---

### 4. `scan_items`

스캔 중 감지된 상품 단위 결과를 저장한다. 분석 서버 응답의 items[] 배열을 그대로 저장하며, SKU 매핑 후 갱신된다.

**연관 기능**: F-028(재고 변화 산출), F-033(바코드 인식 최종 실패 로그)

```json
{
  "_id": "ObjectId",
  "scan_id": 101,
  "section_id": "sec_A1",
  "item_id": 1,
  "sku_id": "SKU-001",
  "barcode": "0075300094713",
  "ocr_text": "ABC-123 EXP 2026-08-30",
  "expiry_date": "2026-08-30",
  "read_success": true,
  "read_method": "barcode",
  "sku_identified": true,
  "quantity": 1,
  "reason": null,
  "retry_count": 0,
  "created_at": "ISODate",
  "updated_at": "ISODate"
}
```

> `read_success`와 `sku_identified`를 분리 관리한다.
> - `read_success`: barcode/OCR 판독 성공 여부 (분석 서버 반환값)
> - `sku_identified`: SKU 마스터 매핑 성공 여부 (SSAFY 측 매핑 결과)
> retry 응답 수신 시 `item_id` 기준으로 해당 도큐먼트를 갱신한다.

**인덱스**
```
{ scan_id: 1, item_id: 1 }                      // unique
{ scan_id: 1, sku_identified: 1 }
{ section_id: 1, created_at: -1 }
```


---

### 5. `alerts`

모든 알림 이벤트를 기록한다. Change Stream을 통해 Web Dashboard 알림 센터에 실시간 Push된다.

**연관 기능**: F-003(유통기한 임박 알림), F-004(유통기한 만료 경고), F-007(FEFO 위반 알림), F-013(재고 부족 경고)

```json
{
  "_id": "ObjectId",
  "alert_id": "alert_20260501_001",
  "site_id": "site_001",
  "alert_type": "expiry_warning",
  "severity": "warning",
  "title": "유통기한 임박 알림",
  "message": "아스피린 500mg (A-3) 유통기한 7일 이내",
  "target": {
    "sku_id": "SKU-001",
    "sku_name": "아스피린 500mg",
    "slot_id": "A-3",
    "zone_id": "zone_A",
    "batch_id": "batch_001",
    "expiry_date": "2026-05-08"
  },
  "status": "unread",
  "read_at": null,
  "created_at": "ISODate"
}
```

**alert_type 목록**

| 타입 | 설명 | severity |
|---|---|---|
| `expiry_warning` | 유통기한 임박 (D-30 이내) | warning |
| `expiry_critical` | 유통기한 위험 (D-7 이내) | critical |
| `expiry_expired` | 유통기한 만료 (D-0 이하) | critical |
| `fefo_violated` | FEFO 위반 감지 | warning |
| `stock_low` | 재고 1~2개 이하 경고 | warning |
| `stock_shortage` | 재고 부족 (안전 재고 이하) | warning |
| `stock_empty` | 재고 소진 (수량 0) | critical |
| `device_disconnected` | 장비 연결 해제 | critical |
| `ocr_failure` | OCR 최종 실패 | info |
| `motion_failure` | 모션 감지 실패 | info |

**인덱스**
```
{ site_id: 1, status: 1, created_at: -1 }
{ site_id: 1, alert_type: 1, created_at: -1 }
{ "target.sku_id": 1, created_at: -1 }
```

---

### 4. `scan_logs`

retry 루프를 모두 소진한 후 최종 실패한 OCR 스캔을 기록한다. 수동 보정 없이 모델 개선 근거로만 활용한다.

**연관 기능**: F-033(바코드 인식 최종 실패 로그 조회), F-034(바코드 인식 정확도 시각화)

> `detection_metrics`가 OCR 정확도 수치를 집계하는 반면, `scan_logs`는 최종 실패 케이스의 상세 정보를 기록한다.

```json
{
  "_id": "ObjectId",
  "scan_id": 101,
  "item_id": 2,
  "site_id": "site_001",
  "slot_id": "A-3",
  "zone_id": "zone_A",
  "section_id": "sec_A1",
  "failure_reason": "sku_mapping_failed",
  "barcode": "0075300094713",
  "ocr_text": "ABC-123 EXP 2026-08-30",
  "confidence": 0.42,
  "retry_count": 3,
  "failure_image_url": "s3://bucket/fail.jpg",
  "created_at": "ISODate"
}
```

**failure_reason 목록**

| 값 | 설명 |
|---|---|
| `barcode_unreadable` | 바코드 판독 불가 |
| `ocr_unreadable` | 바코드 실패 + ocr_text 보조 매핑도 실패 |
| `sku_mapping_failed` | barcode/ocr_text는 읽었으나 SKU 마스터 매칭 실패 → UNKNOWN |
| `confidence_below_threshold` | 바코드 인식 confidence 임계값 미달 |
| `image_blurred` | 이미지 흐림 |
| `occlusion` | 이미지 가림 |
| `unknown` | 기타 |

**인덱스**
```
{ site_id: 1, created_at: -1 }
{ failure_reason: 1, created_at: -1 }
{ slot_id: 1, created_at: -1 }
{ item_id: 1, scan_id: 1 }
```

---

### 7. `motion_logs`

모션 감지 실패 또는 오탐 케이스를 기록한다. 단순 통행을 접근으로 오탐하거나 실제 접근을 감지 못한 케이스를 추적한다.

**연관 기능**: F-035(탐지 정확도 시각화)

> `detection_metrics`가 탐지 정확도 수치를 집계하는 반면, `motion_logs`는 실패·오탐 케이스의 상세 정보를 기록한다.

```json
{
  "_id": "ObjectId",
  "site_id": "site_001",
  "zone_id": "zone_A",
  "log_type": "false_positive",
  "detection_confidence": 0.61,
  "keypoints_detected": ["wrist", "elbow"],
  "motion_pattern": "walking",
  "expected_action": null,
  "actual_action": "passing",
  "failure_clip_url": "s3://bucket/clip.mp4",
  "created_at": "ISODate"
}
```

**log_type 목록**

| 값 | 설명 |
|---|---|
| `false_positive` | 오탐 — 단순 통행을 선반 접근으로 잘못 감지 |
| `false_negative` | 미탐 — 실제 선반 접근을 감지하지 못함 |
| `low_confidence` | 탐지 confidence 임계값 미달 |

**인덱스**
```
{ site_id: 1, created_at: -1 }
{ log_type: 1, created_at: -1 }
{ zone_id: 1, created_at: -1 }
```

---

### 8. `zone_access_events`

Zone 진입·이탈 이벤트를 기록한다. 접근 빈도 시각화와 이상행동 감지의 원천 데이터가 된다.

**연관 기능**: F-017(Zone별 접근 빈도 시각화), F-026(구역 진입·이탈 감지), F-022(이상행동 감지, Post-MVP)

```json
{
  "_id": "ObjectId",
  "site_id": "site_001",
  "zone_id": "zone_A",
  "section_id": "sec_A1",
  "event_type": "entry",
  "entered_at": "ISODate",
  "exited_at": "ISODate",
  "dwell_time_sec": 45,
  "access_confirmed": true,
  "triggered_scan": true,
  "scan_id": 101,
  "created_at": "ISODate"
}
```

**인덱스**
```
{ site_id: 1, zone_id: 1, created_at: -1 }
{ site_id: 1, created_at: -1 }
{ access_confirmed: 1, created_at: -1 }
```

---

### 9. `detection_metrics`

AI 탐지 정확도, OCR 정확도, FPS, Latency 등 수치 데이터를 주기적으로 기록한다. Prometheus + Grafana와 연계하여 시계열 시각화에 활용한다.

`scan_logs`(OCR 실패 상세)·`motion_logs`(모션 실패 상세)와 역할이 다르다. 이 컬렉션은 수치 집계와 추이 분석 전용이다.

**연관 기능**: F-034(OCR 정확도 시각화), F-035(탐지 정확도 시각화), F-036(처리 속도 모니터링)

```json
{
  "_id": "ObjectId",
  "site_id": "site_001",
  "metric_type": "fps",
  "component": "motion_inference",
  "value": 28.5,
  "unit": "fps",
  "threshold": 25.0,
  "is_below_threshold": false,
  "measured_at": "ISODate"
}
```

**metric_type 목록**

| 타입 | 설명 | 단위 | 컴포넌트 |
|---|---|---|---|
| `fps` | 초당 프레임 처리 수 | fps | motion_inference |
| `latency` | 탐지 → 이벤트 발생 지연 | ms | motion_inference |
| `detection_accuracy` | YOLO 탐지 정확도 | percent | motion_inference |
| `barcode_accuracy` | OCR 인식 정확도 | percent | device_control_api |
| `gpu_usage` | GPU 사용률 | percent | motion_inference |

**인덱스**
```
{ site_id: 1, metric_type: 1, measured_at: -1 }
{ is_below_threshold: 1, measured_at: -1 }
{ component: 1, measured_at: -1 }
```

> TTL 인덱스 검토: `detection_metrics`는 장기 보관이 불필요하다. 30일 TTL 인덱스 설정을 검토한다.

---

## Change Stream 활용 요약

| 컬렉션 | 트리거 조건 | Push 대상 |
|---|---|---|
| `inventory_events` | insert | 재고 현황 대시보드 실시간 갱신 |
| `batches` | update | 재고 현황 대시보드 실시간 갱신 |
| `alerts` | insert | 알림 센터 실시간 Push |
| `detection_metrics` | insert (threshold 이탈 시) | AI 모니터링 알림 |

---

## 추후 고려사항

- **TTL 인덱스**: `detection_metrics` 30일 TTL 설정 검토
- **샤딩**: 다중 현장 확장 시 `site_id` 기준 샤딩 검토
- **Change Stream resume token**: 네트워크 단절 후 재연결 시 유실 없이 이어받기 위해 resume token을 Redis에 저장하여 관리