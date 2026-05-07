# Frontend API 피드백 반영 작업 계획

> 작성 기준: 2026-05-07
> 참조: Backend API Feedback — 01 Dashboard

---

## 확정된 변경사항 요약

| # | 항목 | 결정 | 난이도 |
|---|---|---|---|
| §1.1 | envelope meta | 거부 (프론트가 호출시각 자체 기록) | - |
| §1.2 | 비율 0~1 통일 | 수용 | 🟡 |
| §1.4 | capacity → standard_qty | 수용 (DDL 포함) | 🔴 |
| §1.5 | 다국어 (sku_name_en) | 수용 (A안) | 🔴 |
| §1.6 | /scope/zones 신규 | 수용 | 🔴 |
| §1.7 | denormalize (ID+이름) | 수용 | 🟡 |
| §2.1.1 | sparkline 제거 | 수용 | 🟢 |
| §2.1.2 | compare_to prev_period | 수용 | 🟡 |
| §2.2.2 | base_days 추가 | 수용 | 🟢 |
| §2.2.3 | delta_count 명명 | 수용 | 🟢 |
| §2.3 | /dashboard/capacity 재설계 | 수용 | 🔴 |
| §2.3.5 | is_stock_low boolean | 거부 | - |
| §2.4.1 | top-items 단일 응답 | 수용 | 🟡 |
| §2.4.2 | sku_name → display_name | 수용 | 🟢 |
| §2.5.1 | slot_id 제거 + section 추가 | 수용 | 🟡 |
| §2.5.2 | qty → batch_qty | 수용 | 🟢 |
| §2.5.4 | expired status (days_remaining 0+) | 수용 | 🟢 |
| §2.6 | /dashboard/watchlist 폐기 | 수용 | 🟢 |

---

## 작업 순서

### Step 1. DB 스키마 변경 (DDL + 초기 데이터)

**변경 대상: infra/mysql/init/01_ddl.sql**

```sql
-- capacity_settings 테이블
capacity → standard_qty  (컬럼명 변경)

-- skus 테이블
sku_name_en VARCHAR(200) NULL 추가  (다국어)
```

**변경 대상: infra/mysql/init/02_data.sql**

```sql
-- capacity_settings
capacity → standard_qty

-- skus
sku_name_en 영문명 추가
  sku-001: 'Aspirin 500mg'
  sku-002: 'Tylenol 500mg'
  sku-003: 'Ibuprofen 200mg'
  sku-004: 'Amoxicillin 250mg'
  sku-005: 'Omeprazole 20mg'
  sku-006: 'Cetirizine 10mg'
```

**EC2 DB 직접 반영 (볼륨 삭제 후 재초기화 or ALTER)**
```sql
-- MySQL ALTER로 직접 반영
ALTER TABLE capacity_settings CHANGE capacity standard_qty INT NOT NULL;
ALTER TABLE skus ADD COLUMN sku_name_en VARCHAR(200) NULL AFTER sku_name;
UPDATE skus SET sku_name_en = 'Aspirin 500mg'      WHERE sku_id = 'sku-001';
UPDATE skus SET sku_name_en = 'Tylenol 500mg'      WHERE sku_id = 'sku-002';
UPDATE skus SET sku_name_en = 'Ibuprofen 200mg'    WHERE sku_id = 'sku-003';
UPDATE skus SET sku_name_en = 'Amoxicillin 250mg'  WHERE sku_id = 'sku-004';
UPDATE skus SET sku_name_en = 'Omeprazole 20mg'    WHERE sku_id = 'sku-005';
UPDATE skus SET sku_name_en = 'Cetirizine 10mg'    WHERE sku_id = 'sku-006';
```

---

### Step 2. core/ 공통 변경

**core/deps.py**
```python
# Accept-Language 헤더 의존성 추가
def get_language(accept_language: str = Header(default="ko")) -> str:
    return "en" if "en" in accept_language else "ko"
```

**models/common.py**
```python
# SuccessResponse에서 meta 제거 (이미 없으면 skip)
# 비율 필드 주석 추가 (0~1 범위)
```

---

### Step 3. repositories/ 변경

**inventory_repo.py**
```python
# find_skus_by_ids: sku_name_en 컬럼 추가 조회
# find_capacity_settings: capacity → standard_qty
# zones 테이블 조회 메서드 추가 (scope/zones용)
```

**새 파일: repositories/scope_repo.py**
```python
class ScopeRepository:
    # get_zones(site_id) → zones + worst stock_status 집계
```

---

### Step 4. services/ 변경

**dashboard_service.py**
```python
# get_inbound/outbound
  - sparkline 제거
  - compare_to prev_period 추가
  - change_rate 0~1 변환

# get_validity
  - base_days 추가
  - new_since_yesterday → delta_count

# get_capacity (대규모 재설계)
  - scope_summary: standard_coverage(b안), below_baseline_count, total_shortage_qty
  - alert_summary: urgent_count
  - top_attention_list: stock_status 6단계, section/zone 정보 포함
  - standard_coverage = sum(min(qty, standard_qty)) / sum(standard_qty)

# get_top_items
  - inbound + outbound 단일 응답
  - display_name (Accept-Language 기반)

# get_validity_list
  - slot_id 제거
  - section_id, section_name, zone_name 추가
  - qty → batch_qty
  - days_remaining 0 이상 (expired 처리)

# get_watchlist → 삭제
```

**새 파일: services/scope_service.py**
```python
class ScopeService:
    # get_zones(site_id) → zone 목록 + worst stock_status
```

---

### Step 5. api/v1/ 변경

**dashboard.py**
```python
# get_capacity: 응답 구조 재설계
# get_top_items: type 파라미터 제거, 단일 응답
# get_validity_list: 필드 변경
# get_watchlist: 엔드포인트 삭제

# display_name 처리
  → lang = Depends(get_language)
  → service에 lang 전달
  → sku_name_en or sku_name 반환
```

**새 파일: api/v1/scope.py**
```python
# GET /scope/zones
router = APIRouter()

@router.get("/zones")
async def get_zones(...):
    ...
```

**router.py**
```python
# scope 라우터 추가
api_router.include_router(scope.router, prefix="/scope", tags=["scope"])
# watchlist 관련 정리
```

---

### Step 6. 검증

```
1. Swagger에서 전체 dashboard API 테스트
2. /scope/zones 응답 확인
3. Accept-Language 헤더 테스트
4. standard_coverage (b안) 계산 확인
5. top-items 단일 응답 확인
6. /dashboard/watchlist 404 확인
```

---

## 거부 사항 (프론트 회신용)

| # | 항목 | 거부 사유 |
|---|---|---|
| §1.1 | meta envelope | last_full_scan_at 불필요. updated_at은 프론트가 호출 시각 자체 기록 권장 |
| §2.3.5 | is_stock_low | 6단계 stock_status로 충분. 절대 수량 기준 boolean 불필요 |

---

## 커밋 계획

```
Step 1: feat: DB 스키마 개선 (standard_qty, sku_name_en)
Step 2-5: feat: Frontend API 피드백 반영 (dashboard API 개선, /scope/zones 추가)
```