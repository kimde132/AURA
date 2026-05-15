# ADR-032: 식별자 명명 규칙 확정

## 날짜
2026-05-14

## 상태
확정

## 배경
팀마다 site-001/site_001/site01 등 다양한 형태로 식별자를 사용.
AI 서버 calibration.json의 section_code 형태도 미확정 상태였음.

## 결정

### 규칙: {타입}-{식별자} 패턴

#### 장비/SKU류 (여러 개, 숫자 시퀀스)

| 식별자 | 형식 | 예시 |
|--------|------|------|
| site_id | `site-{숫자}` | site-001 |
| plotter_id | `plotter-{숫자}` | plotter-001 |
| camera_id | `camera-{숫자}` | camera-001 |
| sku_id | `sku-{숫자}` | sku-001 |

#### 공간류 (소수, 알파벳)

| 식별자 | 형식 | 예시 | 비고 |
|--------|------|------|------|
| zone_id | `zone-{알파벳}` | zone-A, zone-B | 병원 창고 A구역/B구역 명칭 반영 |

#### AI 서버 calibration 기준

| 식별자 | 형식 | 예시 | 비고 |
|--------|------|------|------|
| section_code | `S-{숫자}` (대문자) | S-1, S-2 | VLM 인식 최적화를 위해 대문자 사용 |

## 이유
- 일관된 형식으로 팀 간 혼동 방지
- section_code 대문자 형식: VLM(Vision-Language Model) 영상 분석 정확도 향상
- 공간류 알파벳: 현장 A구역/B구역 명명과 자연스럽게 매핑

## 영향 범위
- `infra/mysql/init/02_data.sql`: 초기 데이터 식별자 형식 통일
- `docs/api/common_ground.md`: 식별자 체계 예시값 업데이트
- `docs/api/ai_api_spec_final.md`: API 예시값 업데이트
