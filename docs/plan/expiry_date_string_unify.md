# expiry_date string `YYYY-MM-DD` 통일

> 작성일: 2026-05-21
> 상태: 진행 중
> 트리거: 운영 자동 스캔에서 batches_affected[].expiry_date에 시간 정보 포함 datetime 적재 → Pydantic `date` 거부 (`/inventory/events` 500 에러). 시드 fix 후에도 운영 흐름에서 재발.
> 관련 ADR: ADR-044 (batch = (section, sku, expiry_date) 단위 — date 정합)

## 1. 배경

`batches[].expiry_date` 및 `batches_affected[].expiry_date`가 mongo에 datetime(시간 정보 포함) 적재됨. Pydantic `date` 변환이 시간 0이 아닌 datetime을 거부 → ValidationError.

증상:
- `GET /inventory/events?sku_id=...` 500
- `GET /expiry/batches` 500
- 운영 자동 스캔이 진행될 때마다 새 datetime 적재 → fix 후에도 재발

근본:
- BE Pydantic 모델은 `date`로 정의
- mongo는 native date 타입 없음 — ISODate(datetime) 또는 string만
- BE 적재 시점에 datetime 강제 시간 0 처리가 일관되지 않음

## 2. 결정 — string `YYYY-MM-DD`로 통일

### 이유
1. **ADR-044 의미 정합** — batch가 날짜 단위라 데이터 타입도 string date가 자연
2. **타입 안전 영구 해소** — string에 시간 정보 가능성 0
3. **mongo 쿼리 동등** — `YYYY-MM-DD` string 비교는 ISO 정렬 가능, 인덱스 효율 동일
4. **DCA·AI·FE contract 깔끔** — JSON에 string ISO date. DCA·AI·FE 변경 0
5. **datetime 시간 0 강제 코드 제거** — `datetime.combine(...)` 변환 불요

### 영향 범위

| 영역 | 변경 |
|---|---|
| BE 모델 6개 | `date` → `str` |
| BE service ~3 파일 | datetime 비교 → string 비교, 적재 시 `.isoformat()` |
| BE repo ~2 파일 | mongo 쿼리 datetime → string |
| Mongo 마이그레이션 1건 | datetime ISODate → string `YYYY-MM-DD` 변환 |
| 시드 `init-data.js` | `expiry()`/`expiryDays()` 함수가 string 반환 |
| DCA / AI / FE | **변경 0** |

## 3. 변경 위치

### 3-1. BE 모델 변경 (6 곳)

| 모델 | 필드 | before → after |
|---|---|---|
| `models/inventory.py:Batch` | `expiry_date` | `date` → `str` |
| `models/inventory.py:BatchAffected` | `expiry_date` | `date` → `str` |
| `models/expiry.py:ExpiryBatchItem` | `expiry_date` | `date` → `str` |
| `models/expiry.py:FefoViolation` | `expected_expiry`, `actual_expiry` | `date | None` → `str | None` |
| `models/internal.py:ScanItem` | `expiry_date` | `date | None` → `str | None` |
| `models/internal.py:FefoViolation` | `expected_expiry`, `actual_expiry` | `date` → `str` |

`FefoCompliancePoint.date`, `StockTrendItem.date`는 이미 string. 변경 없음.

### 3-2. BE service 변경

- `internal_service.py:_reconcile_section`: batches 적재 시 `expiry_date`를 `.isoformat()`(date) 또는 `[:10]`(datetime) 처리해 string으로
- `inventory_service.register_inbound`: `datetime.combine(...)` 제거. expiry_date를 string으로 적재
- `expiry_service.py`: `_days_remaining`, `_classify_expiry`에 string `YYYY-MM-DD` 받아 처리. `date.fromisoformat` 변환 1회

### 3-3. BE repo 변경

- `inventory_repo.py / expiry_repo.py`: `find_unwound_batches` 등 mongo 쿼리에서 expiry_date 비교 시점에 string으로 비교
- 인덱스는 그대로 (`batches.expiry_date` 인덱스가 string에도 동작)

### 3-4. Mongo 마이그레이션 신설

`infra/mongodb/migrations/20260521_expiry_date_to_string.js`:
- 모든 `batches[].batches[].expiry_date` ISODate → `YYYY-MM-DD` 변환
- 모든 `inventory_events.batches_affected[].expiry_date` ISODate → string 변환
- 멱등 (이미 string인 doc은 skip)

### 3-5. 시드 갱신

`infra/mongodb/init-data.js`:
- `expiry()`, `expiryDays()` 함수가 ISO date string 반환 (`YYYY-MM-DD`)
- 모든 sample doc의 expiry_date는 string

## 4. 작업 순서

### Step 1 — BE 모델 + service + repo 변경 (1 PR)
1. 모델 6개 변경
2. service·repo의 datetime 비교 로직을 string 비교로
3. 시드 `init-data.js` 갱신 (string)
4. 마이그레이션 JS 신설
5. dev EC2 적용:
   - PR 머지 → Jenkins 자동 빌드 (backend 컨테이너 재기동)
   - mongo 마이그레이션 실행 (1회)
   - 시드 재실행 (선택)
   - 검증: `/inventory/events`, `/expiry/batches` 200 OK

### Step 2 — 본 plan 폐기
모든 endpoint 200 OK 확인 후 본 plan 삭제. ADR-044에 cross-link 추가 (date 단위 → string 표현 정합).

## 5. 위험·완화

| 위험 | 완화 |
|---|---|
| Pydantic `date` → `str` 변경 시 다른 endpoint 영향 | 운영 endpoint 응답에 ISO string으로 노출되므로 FE는 그대로 받음. 변환 불요 |
| 기존 datetime doc과 string doc 혼재 시 쿼리 비교 어색 | 마이그레이션 1회로 일괄 변환. 검증 쿼리로 잔여 0 확인 |
| mongo 쿼리에서 `{$lt: ISODate}` → `{$lt: "2026-05-21"}` 변경 | string 정렬이 ISO 형식이라 동등. 인덱스 그대로 사용 가능 |
| 시드와 운영 데이터 형식 불일치 | 시드도 string으로 통일 — `init-data.js` 갱신 동반 |

## 6. 검증

```bash
# Mongo 마이그레이션 후
sudo docker exec mongodb mongosh aura --quiet -u admin -p "$MONGO_PW" --authenticationDatabase admin --eval '
  // string 변환 후 잔여 datetime 0건이어야
  print("batches[].batches[] datetime 잔여:",
        db.batches.countDocuments({"batches.expiry_date": {$type: "date"}}));
  print("inventory_events.batches_affected[] datetime 잔여:",
        db.inventory_events.countDocuments({"batches_affected.expiry_date": {$type: "date"}}));
'

# API 회귀 (500 → 200)
curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $TOKEN" \
  "https://k14s302.p.ssafy.io/api/v1/inventory/events?sku_id=sku-006&limit=10"
curl -s -o /dev/null -w "%{http_code}\n" -H "Authorization: Bearer $TOKEN" \
  "https://k14s302.p.ssafy.io/api/v1/expiry/batches?page=1&limit=10&sort=expiry_asc"
```

## 7. 비고

- DCA·AI·FE 무영향 — JSON 응답 시 ISO date string은 datetime 0:00:00 ↔ string 동등 노출
- ADR-044 본문에 "expiry_date는 string `YYYY-MM-DD`" 한 줄 추가 권장 (본 plan 폐기 시점)
