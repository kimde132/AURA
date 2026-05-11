# ADR-019: Alerts status 4단계 및 필드 정책

- **상태**: 확정
- **날짜**: 2026-05-11

## 배경

`/alerts` 도메인이 운영 진척 추적·denormalize·필드 누락 세 축에서 불일치 상태였다.

```
1. status 3단계 (unread / read / dismissed) 한계
   - "확인은 했는데 처리 진행 중" 상태 표현 불가
   - 운영자가 알림 처리 완료 시점 추적 불가
   - 임의로 dismissed 사용 → 무시했는지 완료했는지 모호

2. severity / title 필드 모델 정의는 있으나 insert 시 미저장
   - models/alerts.py 의 AlertItem.severity 는 Literal 필수 필드
   - 실제 alerts 컬렉션 도큐먼트에는 없음
   - Pydantic 검증 통과 가능했던 이유: list_alerts 가 dict 반환 + response_model=SuccessResponse
   - FE 는 빈 값으로 받게 됨

3. target dict 가 ID 만 보유 → FE 가 SKU/zone/section 이름 별도 조회
   - 알림 카드 1건 노출에 N+1 API 호출 부담
```

ADR-017 후속으로 FE 요청서(494) 에서 정합 요구로 들어옴.

---

## 결정 1. status 4단계 — pending / in_process / completed / cancelled

### 결정

**status enum 을 4단계로 확장하여 운영 진척을 표현 가능하게 한다**

```
신규 4단계         의미                          기존 매핑
─────────────────────────────────────────────────────────
pending           아직 확인하지 않은 상태       ← unread
in_process        담당자 확인 후 처리 중        ← read
completed         처리 완료 (실 조치 끝)        (신규)
cancelled         무효/불필요로 종료            ← dismissed
```

### 마이그레이션

기존 도큐먼트는 일회성 스크립트로 변환:
```
infra/mongodb/migrate_alerts_status.js
  unread    → pending
  read      → in_process
  dismissed → cancelled
```

### 이유

```
운영 진척 표현 가능
  → "확인했으나 처리 미완" 을 in_process 로 명시
  → completed 와 cancelled 를 분리해 무효/조치 구분

read_at 시맨틱 정정
  → status="in_process" 또는 "completed" 진입 시 read_at 갱신
  → 단순 클릭(=read) 이 아닌 "담당자 확인" 시점 기록
```

---

## 결정 2. severity / title insert 정책

### 결정

**alerts 컬렉션 insert 시점에 `severity` 와 `title` 필드를 함께 저장한다**

```
severity 매핑 (alert_type → info | warning | critical)
  expiry_warning  : warning      stock_warning   : warning
  expiry_critical : critical     stock_critical  : critical
  expired         : critical     out_of_stock    : critical
  stock_overstock : info         fefo_violation  : warning

title 매핑 (alert_type → 한국어 라벨)
  expiry_warning  : 유통기한 주의   stock_warning   : 재고 주의
  expiry_critical : 유통기한 위험   stock_critical  : 재고 위험
  expired         : 유통기한 만료   stock_critical  : 재고 위험
  stock_overstock : 재고 초과       out_of_stock    : 재고 소진
                                    fefo_violation  : FEFO 위반
```

`alert_jobs.severity_for` / `alert_jobs.title_for` 헬퍼로 단일 진실 공급원 유지.

### 이유

```
모델 정의와 실제 도큐먼트 정합
  → AlertItem.severity/title 이 필수 필드인데 누락되던 버그 수정
  → response_model 검증이 dict 응답이라 못 잡았던 영역

조회 시 비용 제거
  → severity/title 을 응답 시점에 계산하지 않고 저장값 그대로 사용
  → Change Stream emit 시 payload 가 곧바로 완전한 정보가 됨

i18n 보완
  → title 은 한국어 라벨 (현 운영 기준)
  → 다국어 필요 시 FE 가 alert_type 키로 i18n 분기 (ADR-007 정책)
```

---

## 결정 3. target denormalize — display_name / zone_name / section_name

### 결정

**alert insert 시점에 `target` dict 에 SKU 와 위치 이름을 denormalize 저장한다**

```
target 표준 필드
  sku_id        + display_name      (sku_map[sku_id].sku_name)
  zone_id       + zone_name         (section_map[section_id].zone_name)
  section_id    + section_name      (section_map[section_id].section_name)
  slot_id       (참고용)
  + alert_type 별 추가 필드 (days_remaining / capacity_rate / batch_id 등)
```

스케줄러(`alert_jobs`) 와 InternalService 양쪽 모두 동일 패턴 적용.

### 이유

```
N+1 호출 제거
  → 알림 카드 1건 표시에 SKU/zone/section API 별도 호출 불필요
  → 대량 알림 목록 페이지의 응답 시간 단축

이름 변경 시점의 스냅샷
  → SKU 이름이 추후 변경되어도 알림 시점의 이름이 유지
  → 감사·이력 측면에서 더 정확
```

---

## 결정 4. 응답 요약 카운트 — in_process_count / critical_count

### 결정

**`AlertsListResponse` 에 `pending_count`, `in_process_count`, `critical_count` 추가**

```
pending_count    : status=pending 건수 (구 unread_count 의 후신)
in_process_count : status=in_process 건수
critical_count   : severity=critical 건수 (status 무관)
```

### 이유

```
운영 대시보드용 카운트 단일 응답
  → 헤더 배지/탭 UI 에 필요한 카운트를 list 호출 1회로 처리

unread_count 명칭 정리
  → unread 상태 자체가 사라졌으므로 pending_count 로 rename
  → 의미와 키 이름의 정합
```

---

## 거부된 방향

```
priority 개념 도입
  → severity (info/warning/critical) 와 의미 중복
  → 단일 축으로 통일

title / message 필드 제거
  → 자유 텍스트 메시지("유통기한 5일 남음")가 운영자 직관에 유리
  → frontend i18n 과 backend 메시지 병행 (ADR-007 정책 따름)

severity / title 을 조회 시점 계산
  → 매번 alert_type → enum 매핑 → 응답 변환 비용
  → Change Stream emit payload 도 변환 부담
  → insert 시점 저장으로 단순화
```

---

## 의존 사항

| 항목 | 내용 | 담당 |
|---|---|---|
| ADR-017 / 알림 도메인 | 본 ADR 과 정합 유지 | 본 ADR 과 정합 유지 |
| 마이그레이션 스크립트 | `infra/mongodb/migrate_alerts_status.js` | DBA (1회 실행) |
| Change Stream | `core/changestream.watch_alerts` emit payload | 변경 없음 (도큐먼트 그대로 전달) |
| FE i18n | alert_type 키 매핑 보강 | FE |
