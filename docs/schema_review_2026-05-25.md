# DB Schema 검토 — 2026-05-25 v3 baseline

## 요약

전반적으로 **정규화 적절**. 큰 구조 변경 불필요. 일부 minor 개선 백로그만 식별.

데이터 일관성 (FK / 인코딩 / SKU id 형식) 은 본 baseline 으로 안정.

## 1. 계층 구조 (5-level deep)

```
customers (1 row: DHL Korea)
└─ regions (1 row: Singapore)
   └─ sites (2 rows: 한사랑 / 365약국)
      └─ zones (5 rows: zone-A/B/C/C-001/D)
         └─ sections (13 rows: S-1~S-14, S-3 삭제됨)
```

**평가**: 5단계가 깊긴 하지만 multi-tenant SaaS 패턴 (customer 가 여러 region 운영, region 이 여러 site) 으로 정당. 현재는 1-1-1 의 trivial chain.

**Backlog 후보 (낮음)**:
- customers / regions 가 1 row 씩만이라 sites 에 customer_name / region_name 컬럼으로 흡수 가능. 코드 단순화. 단 multi-tenant 확장 시 다시 정규화 비용 → **유지 권장**.

## 2. 핵심 테이블

| 테이블 | rows | 평가 |
|---|---|---|
| `customers` | 1 | trivial — 위 backlog |
| `regions` | 1 | trivial — 위 backlog |
| `sites` | 2 | OK |
| `zones` | 5 | OK |
| `sections` | 13 | OK (S-3 삭제 반영) |
| `skus` | 22 | OK — 모든 ID 가 13~14자리 숫자 (rename 완료) |
| `capacity_settings` | 22 | OK — unique (site, sku, section) 보장 |
| `users` | 4 | OK |
| `alert_settings` | 18 | 완화된 thresholds 반영 |
| `monthly_consumption` | 108 | 시드 |
| `image_assets` | 123 | metadata 적재 |

## 3. FK / 무결성

| 종류 | 상태 |
|---|---|
| capacity_settings → skus | OK (rename 후 FK 동기화 완료) |
| capacity_settings → sections | OK |
| refill_requests → skus | OK |
| monthly_consumption → skus | OK |
| zones → sites | OK |
| sections → zones | OK |
| users.site_id → sites | OK |
| zone_permissions → users / zones | OK |

**orphan rows: 0**. 모든 FK 일관.

## 4. Mongo collections

| Collection | 평가 |
|---|---|
| `batches` | (site_id, sku_id) unique. section_id 도 doc 안에 있음. NoSQL 패턴 적절 |
| `alerts` | target field 가 nested dict (sku/section/zone 등). 검색 효율 위해 알림 fanout 시 flat key 도 가능하지만 현재 OK |
| `inventory_events` | append-only event log. 적절 |
| `scan_states` | scan_id 별 상태 trace. 적절 |
| `image_assets` | binary metadata |

## 5. 인덱스 권고 (낮은 우선순위)

| 테이블 | 인덱스 후보 | 효과 |
|---|---|---|
| `capacity_settings` | (sku_id) 단일 | sku 조회 시 빠른 lookup (현재 UNIQUE(site,sku,section) 의 leftmost 가 site 라 sku 단독 검색은 full scan) |
| `monthly_consumption` | (sku_id, year, month) UNIQUE | 중복 방지 |

운영 부하 발생 시점에 적용 권장. **현재 demo 데이터 규모에선 불필요**.

## 6. 의미 없거나 미사용 컬럼

- `skus.warning_days`, `skus.critical_days` — 항상 NULL. 기본 thresholds 가 `alert_settings` 에서 site 단위로 결정되므로 SKU 별 override 없으면 미사용. **제거 검토 가능**.
- `skus.is_temp` — 항상 0 (rename 후 tmp- 접두어 SKU 모두 정식 ID 로 통합). **deprecate 검토**.

## 7. 데이터 일관성 (이번 baseline 통해 해결)

| 이전 issue | 해결 |
|---|---|
| 사용자명/SKU명 mojibake (UTF-8 → cp1252 → UTF-8 이중 인코딩) | fix-encoding.sql → 02_data.sql 통합 |
| `tmp-` 접두어 SKU id | rename-skus-to-barcode.sql → 13자리 숫자 통합 |
| capacity_settings SKU id 15자리 (SUBSTRING 버그) | fix-sku-id-15-to-13.sql → 13자리 보정 |
| zone-A 의 sku-001/002/003 잔재 | restructure-zone-a.sql → zone-B 로 이동 |
| dashboard 에 정상 status zone 없음 | add-zone-c.sql → zone-C-001 신규 (전체 정상) |
| 알림 기준 빡빡 (105/95/70/20) | alert_settings UPDATE → 120/80/50/20 (완화) |

## 결론

- **즉시 조치 없음**. 현재 baseline 그대로 안정.
- **backlog (낮은 우선순위)**: customer/region flatten, skus.warning_days / is_temp 제거, capacity_settings sku_id 인덱스
- **다음 컨테이너 재초기화** (`docker compose down -v && up`) 시 본 baseline (02_data.sql) 한 번에 적재 — 사후 fix SQL 적용 불필요
