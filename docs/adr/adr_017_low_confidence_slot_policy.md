# ADR-017: 저신뢰도 슬롯 처리 정책

- **상태**: 확정
- **날짜**: 2026-05-09

## 배경

기업 분석 서버는 재촬영 루프(`next_action`)를 통해 한 슬롯에 대해
여러 번 시도한 끝에 "최선의" 결과를 반환한다. 그럼에도 confidence 80% 미만으로
보고된 슬롯은 재촬영 후에도 인식 자체가 불확실한 상태다.

```
초기안: pendingReview 큐
  → 저신뢰 결과를 별도 큐에 모아 운영자가 수동 보정
  → MVP 범위에서는 운영 부담만 증가
  → 큐 적체 시 데이터 일관성 추적이 더 어려워짐

문제 정의
  → "낮은 confidence 결과를 어떻게 다룰 것인가"
  → 강제 반영 vs 별도 큐 vs 무시 + 다음 스캔 보정 의 3안 중 선택 필요
```

---

## 결정 1. 저신뢰 슬롯 — scan_logs 기록 + 배치 갱신 제외

### 결정

**confidence 80% 미만 슬롯은 scan_logs에 기록하고,
delta 계산 및 배치 갱신에서 제외 (before 값 유지)**

### 구현

```python
# InternalService process_scan_result 내부
CONFIDENCE_THRESHOLD = 0.80

for sr in slot_results:
    confidence = sr.get("confidence") or 0.0
    if confidence < CONFIDENCE_THRESHOLD:
        await self.scan_repo.insert_scan_log({
            "scan_id": scan_id,
            "section_id": section_id,
            "slot_id":   sr["slot_id"],
            "failure_reason": "confidence_low",
            "confidence": confidence,
            ...
        })
        # delta 계산/배치 갱신 단계로 진입하지 않음
        continue
    # confidence >= 0.80 인 슬롯만 reconcile
```

### 이유

```
재촬영 루프 이후 결과
  → 분석 서버가 이미 next_action 으로 여러 번 시도한 결과
  → 그럼에도 80% 미만이면 추가 재촬영 가치 낮음

재고 오염 방지
  → 낮은 신뢰도 데이터를 그대로 반영하면
    오히려 정확한 before 값이 잘못된 after 로 덮임
  → 이후 FEFO 판정·재고 차감의 근거가 흔들림

다음 스캔 보정
  → 동일 Section 다음 트리거(이벤트/순찰)에서 자연스럽게 재측정
  → 운영자 개입 없이 자기보정(self-correcting) 흐름
```

---

## 결정 2. 다음 스캔 자연 보정 — pendingReview 큐 미사용

### 결정

**별도 검토 큐를 두지 않는다. scan_logs 만 남기고 다음 스캔 결과로 자연스럽게 덮어씌운다**

```
저신뢰 슬롯의 after_qty / 배치 정보
  → 갱신하지 않음 (before 값 그대로 유지)

다음 동일 Section 스캔
  → 동일 슬롯이 80% 이상으로 인식되면 정상 reconcile
  → 80% 미만 지속되면 다시 scan_logs 기록만, 갱신 보류
```

### 이유

```
운영 단순성
  → 운영자가 별도 검토 화면을 보지 않아도 됨
  → 큐 적체 / 누락 위험 제거

데이터 일관성
  → 단일 진실 공급원: batches 컬렉션
  → 보류 상태가 따로 존재하지 않으므로 추적 단순

재촬영 빈도
  → ADR-014 의 Section 단위 트리거가 충분히 잦음
  → 자기보정에 필요한 시간 짧음
```

---

## 거부된 방향

```
pendingReview 큐
  → 운영 복잡도 증가 (별도 화면, 보정 권한, SLA 정의 필요)
  → MVP 가치 낮음

저신뢰 결과 강제 반영
  → 정확한 before 값이 잘못된 after 로 덮임
  → 재고 오염 → FEFO 판정·차감 근거 약화

저신뢰 슬롯에 한해 추가 재촬영 트리거
  → 분석 서버가 이미 재촬영 루프 수행 후 결과 반환
  → Device Control 측에서 추가 반복은 중복 작업
```

---

## 의존 사항

| 항목 | 내용 | 담당 |
|---|---|---|
| InternalService | `_reconcile_slot` 진입 전 confidence 필터 | BE (구현 완료) |
| ADR-013 노이즈 필터 | delta ≤ 1 보류와 별도, AND 조건이 아닌 OR 단계 분리 | 본 ADR과 정합 유지 |
| 모니터링 | scan_logs 의 `failure_reason="confidence_low"` 추세 관찰 | 관리자 페이지 |
