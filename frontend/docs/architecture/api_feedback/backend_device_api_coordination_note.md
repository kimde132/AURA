# Backend ↔ Frontend Coordination Note — Device / Scan API

> 🚧 **마일스톤 이후 재정립 예정** (2026-05-16 결정)
> 본 문서의 협의 항목은 이번 마일스톤 종료 후 별도 사이클에 재정립하여 backend에 전달 예정.
> MVP 범위 내 frontend 차단 항목 없음 — Section 등록 드래그 UI는 [pending §2.44 Post-MVP 이연](../../progress/pending_design_decisions.md) 결정.
> 이번 마일스톤 전 backend 협의는 [requests/backend_milestone_request.md](requests/backend_milestone_request.md) 만 사용.
>
> 작성: 2026-05-13, FE 담당 김보경
> 대상: 백엔드 담당자 (Day 3 이후 전달)
> 목적: 프론트가 장비 제어 API(`/move`, `/set-position`, `/get-position`, `/shot-image`)와 분석/Scan 결과 API를 호출할 경로·인증·계약을 합의하기 위한 사전 노트
> 관련 문서:
> - `frontend/docs/SSAFY 연동용 최종 정리 문서.md` (§7 장비 제어 FastAPI, §8~§11 Section / 분석 응답, §22 Calibration)
> - `docs/00_feature_spec.md` (H-002 장비 제어, F-031 재고 변화 산출, F-038/F-039 모니터링)
> - `frontend/docs/api_connection_plan.md` (기존 API 연결 계획)

---

## 1. 배경

연동 문서 §0 에 따르면 SSAFY 측 구현 범위는 다음을 포함합니다.

- 장비 제어 FastAPI 자체 구현 (현장 로컬)
- Section 좌표 저장 / scan 상태 관리 (클라우드 백엔드)
- 분석 서버 호출 (클라우드 백엔드)
- 결과 DB 저장 및 SKU 매핑 (클라우드 백엔드)

현재 시스템 구조(`docs/00_feature_spec.md` §2 시스템 아키텍처 흐름)는 다음과 같습니다.

```
[프론트(웹)] ──▶ [AWS 클라우드 FastAPI 백엔드] ──▶ [현장 분석 서버 / 장비 FastAPI]
```

즉 프론트가 직접 만나는 정상 계층은 **클라우드 백엔드 한 곳**입니다.
그러나 Section 등록 화면(연동 §8-1, §21-1)과 Scan Console 화면(연동 §21-2)은 다음 같은 **장비 측 원자 액션**을 호출해야 합니다.

- `POST /shot-image` → JPEG 바이너리 (Section 등록 시 사용자에게 보여줄 라이브 스냅샷)
- `GET /get-position` → 현재 x/y/z 좌표 (Section 등록 저장 시 사용)
- `POST /set-position`, `POST /move` → Scan 실행 화면에서 현재 동작 표시·재시도

문제는 이 장비 FastAPI가 **현장 로컬 네트워크**에 있고, 프론트는 클라우드/사외에서 접속한다는 점입니다.

---

## 2. 선택지

### 옵션 A — 클라우드 백엔드 프록시 (권장)

```
프론트 ── HTTPS / JWT ──▶ 클라우드 FastAPI ── 내부 HTTP / mTLS / VPN ──▶ 현장 장비 FastAPI
```

백엔드가 다음 엔드포인트를 노출합니다.

| 클라우드 백엔드 엔드포인트 (제안) | 내부 호출 | 비고 |
|---|---|---|
| `GET /sites/{site_id}/device/position` | `GET /get-position` | 현재 좌표 반환 |
| `POST /sites/{site_id}/device/set-position` | `POST /set-position` | body: `{position_type, section_id, ...}` |
| `POST /sites/{site_id}/device/move` | `POST /move` | body: `{direction, distance_mm}` |
| `POST /sites/{site_id}/device/shot-image` | `POST /shot-image` | 응답: `image/jpeg` 또는 S3 임시 URL |
| `POST /scans` | 분석 루프 시작 | body: `{section_id, mode}` |
| `GET /scans/{scan_id}` | scan 상태 폴링 | 또는 Socket.io `scan_state` 이벤트 |
| `GET /scans/{scan_id}/items` | scan_items | 분석 응답 누적 |
| `POST /scans/{scan_id}/retry` | retry 트리거 | target_item_id |

**장점**
- 인증/권한이 한 곳에서 일관 처리됨 (JWT, Zone 권한, site 권한)
- 다중 현장 확장 시 `{site_id}` 라우팅만으로 자연 확장 (연동 §2 MQTT 토픽 설계와 일치)
- CORS · TLS · 내부망 보안 · 사외 노출 차단 — 모두 백엔드가 처리
- 장비 FastAPI 인터페이스 변경에 프론트가 영향받지 않음
- F-038/F-039 텔레메트리(장비 상태, FPS/Latency) 수집도 같은 프록시에서 캡처 가능

**단점**
- 백엔드에 프록시 레이어 + (대용량) 이미지 스트리밍 처리 부담
- 응답 지연 1 hop 추가 (실측 필요 — Section 등록 라이브뷰가 끊겨 보이면 안 됨)

### 옵션 B — 프론트가 장비 FastAPI 직접 호출

```
프론트 ── HTTP(LAN) ──▶ 현장 장비 FastAPI
프론트 ── HTTPS ──▶ 클라우드 FastAPI  (Section / Scan 메타데이터 저장만)
```

**장점**
- 라이브뷰 지연이 가장 짧음
- 백엔드 부담 적음

**단점 (큰 단점)**
- **사외 접근 불가** — 클라우드에서 운영자가 접속해도 동작 안 함. 현장 PC에서만 운용 가능.
- 인증/CORS를 장비 FastAPI 측에서 처리해야 함 (장비 측은 인증 책임을 지지 않는 게 일반적)
- 다중 현장 시 IP/포트 매핑·NAT·HTTPS 인증서를 사이트마다 관리해야 함
- 보안 노출 — 장비 제어 API가 사외에 직간접 노출될 위험

### 옵션 C — Mock-First (병행 진행)

백엔드 결정 전이라도 프론트는 인터페이스 계약을 가정한 mock으로 화면을 먼저 만들 수 있습니다.
프로토타입 검증 후 옵션 A/B로 교체합니다.

- `frontend/src/mocks/deviceMock.js`, `scanMock.js`, `calibrationMock.js` 추가
- API 클라이언트는 `apiClient` 추상화 뒤에서 mock ↔ 실서버 토글 (`VITE_USE_MOCKS=true`)

---

## 3. 협의가 필요한 항목 (체크리스트)

### 3.1 경로
- [ ] 옵션 A / B / 하이브리드 중 무엇으로 갈 것인가
- [ ] 옵션 A 선택 시 클라우드 백엔드의 엔드포인트 네이밍 (위 표 안 vs 백엔드 컨벤션)
- [ ] 옵션 A의 이미지 응답 방식 — (a) `image/jpeg` 바이너리 스트리밍, (b) S3 임시 URL 반환, (c) Base64 (연동 §7-4 권장 안 함)

### 3.2 Scan 상태 전파
- [ ] scan 진행률을 **폴링**(`GET /scans/{scan_id}` 1~2s 간격) vs **Socket.io push** 중 무엇으로 줄지
  - 이미 `develop/fe` 브랜치에 dashboard용 Socket.io가 활성화되어 있음 — `scan_state`, `scan_item_added` 채널 추가 협의 필요
- [ ] next_action 진행 단계가 어디까지 노출될지 (move/shot/analyze 각 단계 vs 최종 결과만)

### 3.3 Section / Scan 데이터 계약
- [ ] `POST /sections` 요청·응답 스키마 (연동 §8-2의 JSON 기준 합의)
- [ ] `scan_items` 응답에 SKU 매핑까지 완료된 상태로 줄지, raw barcode/ocr_text만 줄지 (연동 §3-5 권장: raw 저장 후 SKU 갱신 → 클라이언트는 SKU 매핑 완료본만 보길 원함)
- [ ] `inventory_snapshots` 응답에 UNKNOWN row 포함 여부 (연동 §14-4 권장 포함)
- [ ] 이전 scan 대비 변화량(`section_total_change`, `sku_change[]`) 응답 위치 — `GET /scans/{id}/summary` 신설 여부

### 3.4 인증·권한
- [ ] 장비 액션은 어떤 권한이 필요? (현장 재고 관리자 + Zone 권한? 운영 관리자만?)
- [ ] site_id가 URL path에 들어가는지 query / JWT claim 에 들어가는지

### 3.5 에러·재시도
- [ ] 장비 timeout · MQTT 단절 시 백엔드가 반환하는 에러 모델 (HTTP status / 에러 코드 / `reason` 필드)
- [ ] retry 한도 초과 시 알림 발생 채널 (Alerts API vs scan 응답 안)

### 3.6 Calibration
- [ ] Calibration JSON(연동 §20) 저장 위치 — DB row 1건 vs S3 파일 vs settings 테이블
- [ ] 측정값 변경 시 어떤 권한이 필요한지 (모니터링 담당자만?)

---

## 4. 결정 결과에 따른 프론트 작업 분기

| 결정 | 영향 받는 프론트 모듈 |
|---|---|
| 옵션 A 확정 | `src/api/deviceApi.js`·`scanApi.js` 신설, baseURL 단일 (`apiClient`) |
| 옵션 B 확정 | `apiClient`와 별개로 `localDeviceClient` 추가, env로 site별 장비 host 주입 |
| 폴링 vs Socket.io | `src/store/scanStore.js` 의 상태 머신 갱신 방식이 결정됨 |
| 이미지 응답 형식 | Section Register 페이지의 캔버스 렌더링 코드(블롭 URL vs `<img src=URL>` vs base64) 결정됨 |
| Snapshot UNKNOWN row 포함 | Dashboard·Section Detail 의 데이터 정규화 위치 결정됨 |

---

## 5. 다음 행동 (제안)

1. 본 노트를 백엔드 담당자에게 공유하고 §3 체크리스트 합의
2. 결정되지 않은 항목은 `frontend/docs/pending_design_decisions.md` 의 §2 신규 항목(예: §2.22 Device API 경로)으로 옮겨 트래킹
3. 합의 완료 후 `frontend/docs/api_connection_plan.md` 와 `ui_api_mapping.md` 에 엔드포인트·이벤트·에러 모델 반영
4. mock-first 단계가 필요하면 §2의 옵션 C 인터페이스로 프론트가 선행 진행 가능
