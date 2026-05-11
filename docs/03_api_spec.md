# 03. Backend API 명세

> 운영 Swagger: https://k14s302.p.ssafy.io/api/v1/docs
> 본 문서는 엔드포인트 인덱스이며, 요청/응답 상세 스키마는 Swagger 우선.

---

## 공통

### Base URL
```
https://k14s302.p.ssafy.io/api/v1
```

### 인증
모든 API는 JWT 인증 필요 (로그인 제외).
```
Authorization: Bearer {access_token}
```

### 다국어
```
Accept-Language: en  → display_name = sku_name_en
Accept-Language: ko  → display_name = sku_name (기본)
```

### 응답 구조
```json
{
  "success": true,
  "data": { ... },
  "message": null
}
```
실패 시 `success: false, data: null, message: "에러 메시지"`.

### HTTP 상태 코드
| 코드 | 설명 |
|---|---|
| 200 | 성공 |
| 201 | 생성 성공 |
| 400 | 잘못된 요청 |
| 401 | 인증 실패 |
| 403 | 권한 없음 |
| 404 | 리소스 없음 |
| 409 | 중복 충돌 |
| 500 | 서버 오류 |

### 데이터 Scope
사용자 역할에 따라 조회 범위 자동 적용:
| 역할 | Scope |
|---|---|
| super_admin | 전체 site |
| ops_manager | 소속 site → 전체 zone |
| field_manager | 소속 site → 배정된 zone만 |
| ai_monitor | 소속 site → 기술 콘솔 전용 |

---

## 1. 인증 (Auth)

```
POST  /auth/login        → access_token 반환 (is_first_login 플래그 포함)
POST  /auth/logout       → JWT jti Redis 블랙리스트 등록
PATCH /auth/password     → 비밀번호 변경
```

---

## 2. 글로벌

```
GET /scope/zones         → zone 목록 + worst stock_status (드릴다운용)
```

---

## 3. 대시보드 (KPI 카드 — 비동기 병렬 호출, ADR-005)

```
GET /dashboard/inbound        → 입고 KPI (cases, units, change_rate 0~1)
GET /dashboard/outbound       → 출고 KPI
GET /dashboard/validity       → 유통기한 위험 현황 (base_days, delta_count)
GET /dashboard/capacity       → 재고 충족률 (scope_summary, alert_summary, top_attention_list)
GET /dashboard/top-items      → 입출고 Top5 (단일 응답, type=inbound|outbound)
GET /dashboard/validity-list  → 유통기한 임박 목록
```

### 공통 쿼리 파라미터
```
zone_id      string  optional
start_date   string  optional   ISO8601
end_date     string  optional   ISO8601
compare_to   string  optional   prev_day | prev_week | prev_month
```

### standard_coverage 계산식
```
sum(min(currentQty, standard_qty)) / sum(standard_qty)
→ 상한 100% (overstock SKU 왜곡 방지)
```

---

## 4. 재고 관리 (Inventory)

```
GET  /inventory/stock        → 재고 현황 (table)
GET  /inventory/batches      → 배치 목록 (FEFO 정렬, is_priority 포함)
GET  /inventory/events       → 재고 이벤트 이력 (페이지네이션)
POST /inventory/manual       → 수동 재고 조정 (delta < 0만 허용)
POST /inventory/inbound      → 수동 입고 등록 (expiry_date + qty)
```

### 응답 표현 정책 (ADR-011)
- 응답 필드: `slot_id` 제외, `section_id` / `section_name` 포함 (화면 최소 단위 = section)
- denormalize: SKU ID + `display_name` 동봉

---

## 5. 유통기한 / FEFO (Expiry)

```
GET /expiry/batches         → 배치별 유통기한
GET /expiry/risk-items      → 위험 품목 (warning/critical/expired 분류)
GET /expiry/fefo/compliance → FEFO 준수율 (기간별 trend 포함)
GET /expiry/fefo/violations → FEFO 위반 목록
GET /expiry/fefo/by-zone    → Zone별 FEFO 현황
```

### FEFO 위반 감지 (ADR-013)
- 피킹 시 `batch_1.qty == 0` 이어야 하는데 after 스캔에서 잔존 → 위반
- 노이즈 필터: `|delta| ≤ 1` 시 보류
- 보충은 FEFO 준수 가정 (감지 안 함)

---

## 6. 운영 통계 (Analytics)

```
GET /analytics/consumption        → 월별 소모량 (sku_id × year/month)
GET /analytics/outbound-frequency → 출고 빈도 분석
GET /analytics/zone-access        → Zone 접근 현황
GET /analytics/stats              → 통계 요약 (expiry/fefo/inventory)
GET /analytics/events             → 이벤트 목록 (category 필터)
GET /analytics/kpi                → KPI 현황 (inventory_accuracy, fefo_compliance ...)
```

---

## 7. 알림 (Alerts)

```
GET   /alerts                       → 알림 목록 (unread_count 포함)
PATCH /alerts/{alert_id}            → 상태 변경 (read / dismissed)
GET   /alerts/settings              → 임계값 설정 조회
PATCH /alerts/settings/{alert_type} → 임계값 수정
```

### 알림 발송 조건 (ADR-012)

**유통기한**
```
normal → expiry_warning   : 발송
normal → expiry_critical  : 발송
expiry_warning → expiry_critical : 발송
any → expired             : 발송
회복                       : 발송 없음
```

**재고**
```
watch → warning         : 발송
warning → critical      : 발송
critical → out_of_stock : 발송
any → overstock         : 발송
normal, watch           : 발송 없음
회복                     : 발송 없음
```

---

## 8. AI 모니터링 (Monitoring)

> `ai_monitor` 역할 전용.

```
GET /monitoring/scan-logs     → 스캔 실패 로그 (failure_reason 필터)
GET /monitoring/ocr-accuracy  → OCR 정확도 시각화
GET /monitoring/motion-logs   → 모션 감지 실패 로그
GET /monitoring/metrics       → AI 감지 메트릭 (fps/latency/...)
GET /monitoring/device-status → 장비 상태 (Jetson, OAK-D 등)
GET /monitoring/system-logs   → 시스템 로그
```

---

## 9. 관리자 (Admin)

> `super_admin`, `ops_manager` 역할 전용.

```
GET   /admin/users
POST  /admin/users
PATCH /admin/users/{user_id}

GET    /admin/users/{user_id}/permissions
POST   /admin/users/{user_id}/permissions
DELETE /admin/users/{user_id}/permissions/{zone_id}

GET   /admin/skus
POST  /admin/skus

GET   /admin/capacity-settings
PATCH /admin/capacity-settings
```

---

## 10. 내부 수신 (Internal)

> Device Control API 전용. 외부 클라이언트 접근 금지 (ADR-016).
> 현재 무인증 (네트워크 신뢰 가정, 향후 API key/mTLS 도입).

```
POST /internal/scan/result        → 스캔 결과 수신
POST /internal/scan/item-update   → 스캔 항목 retry 갱신
```

### `POST /internal/scan/result` 처리 순서
```
1. scan_sessions RUNNING upsert
2. section 단위 before snapshot
3. slot_results 순회
   - confidence < 0.80 → scan_logs 기록 후 스킵 (ADR-017)
   - SKU 매핑 (barcode 우선)
   - depth_mm → after_qty 환산
   - delta = after - before, |delta| ≤ 1 → 노이즈 스킵
   - 피킹 → FEFO 차감 + 위반 감지
   - 보충 → OCR expiry 기반 신규/병합
4. replace_batches + insert_inventory_event
5. FEFO 위반 시 alerts insert
6. scan_sessions FINISHED + 집계값 갱신
```

---

## 재고 상태 6단계 (capacity_rate 기준)

```
out_of_stock : qty == 0
critical     : 0    < rate < 0.20
warning      : 0.20 ≤ rate < 0.70
watch        : 0.70 ≤ rate < 0.95
normal       : 0.95 ≤ rate ≤ 1.05    (알림 없음)
overstock    : rate > 1.05

capacity_rate = currentQty / standard_qty
```

---

## 유통기한 상태 4단계

```
expired         : days_remaining ≤ 0
expiry_critical : 0 < days_remaining ≤ critical_days  (기본 7)
expiry_warning  : critical_days < days_remaining ≤ warning_days  (기본 30)
normal          : days_remaining > warning_days

SKU별 임계값(skus.warning_days/critical_days) NULL 이면 alert_settings 기본값 사용
```

---

## API 설계 원칙 (07_decisions.md)

```
1. 비율 필드는 0~1 범위 통일
2. 표시용 응답은 ID + 이름 함께 (denormalize)
3. 다국어는 Accept-Language 헤더
4. 화면 최소 공간 단위 = section
5. 재고 상태는 비율 기반 6단계
6. 충족률 상한 100%
7. 관련 데이터는 단일 엔드포인트 통합
8. envelope 최소화
9. 상태 라벨은 코드값, 번역은 프론트 i18n
```

### 거부된 요청
```
meta envelope         : 프론트가 호출 시각 자체 기록
is_stock_low boolean  : 6단계로 충분
피킹 배치 직접 추론   : 다수 동시 피킹 시 신뢰도 없음
보충 후 OCR 역추적    : 보충은 FEFO 준수 가정으로 불필요
```
