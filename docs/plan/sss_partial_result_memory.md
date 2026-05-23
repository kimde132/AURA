# SSS Partial-Result Memory (row/col grid) — Design

> 상태: **Design / Pre-implementation** (2026-05-22).
> 본 문서는 임베디드 팀 review 대상. 코드 변경은 본 PR에 포함하지 않음.

## 1. 문제 정의

### 현상

박스가 선반 위 **2D 격자(row × col)** 로 진열되어 있는 상태에서:

1. DCA가 카메라 한 위치에서 `analyze_overview` 호출 → SSS가 일부 박스 감지 실패 (라벨 흐림, 각도 등)
2. SSS가 `retry_target_ids` 반환 + `next_action=MOVE_RIGHT/LEFT/UP/DOWN` 으로 카메라 이동 지시
3. DCA가 위치 조정 → `analyze_retry` 호출
4. **문제**: 조정된 위치에서 frame 밖으로 나가버린 박스(직전에 잘 인식되던 박스)가 다음 응답에 안 들어옴
5. 결과: 직전 confirmed item을 잃고 다시 retry 필요 → 무한 retry 또는 final scan_items 누락

### user 시연 인용 (2026-05-22)

> "안에 물품이 depth없이 박스형태로 2차원 행렬로 쌓인다 가정했을때, overview로 모든 스캔한 아이템중 제대로 감지못한 아이템을 새로 스캔할때 위치를 조정하면 또 기존에 잘되던 아이템이 다시 감지가 안되는 경우가 있기 때문에 캐시? 혹은 단기 메모리 형태로 저장하고 다시 SSS에 넘겨줘야하기 때문이다."

## 2. 현재 인프라 (이미 존재)

[`edge/device_control_api/app/models/analysis.py`](../../edge/device_control_api/app/models/analysis.py) 의 `AnalysisResponse` 모델은 이미 partial-result 개념을 갖고 있음:

```python
class AnalysisResponse(BaseModel):
    next_action: str            # SECTION_FINISH | MOVE_* | NEXT_AREA | MOVE_*_SECTION
    retry_target_ids: list[int] # 추가 retry 필요한 item_id 목록
    items: list[AnalysisItem]                # 이번 응답에서 본 모든 item
    confirmed_items: list[AnalysisItem]      # ★ 이번 응답에서 확정된 item
    pending_items: list[AnalysisItem]        # 보류 (read_success=False 또는 confidence 낮음)
    retry_items: list[AnalysisItem]          # retry 후보
    skipped_items: list[AnalysisItem]        # 건너뜀
```

그리고 [`scan_queue.py`](../../edge/device_control_api/app/api/v1/scan_queue.py) 의 `_scan_overview_or_retry` 가 `retry_target_ids` 분기 + retry 호출 처리.

**Gap**: 매 SSS 호출 응답을 그대로 처리하지만, **호출 간 confirmed_items 누적 메모리가 없음**. 카메라 이동 후 직전 confirmed item이 사라지면 그대로 잊혀짐.

## 3. 제안 디자인

### 3-1. Accumulator (스캔 단위 단기 메모리)

DCA 내부에 `ScanItemAccumulator` 도입. 한 `scan_id` 라이프사이클 동안만 살아있음:

```python
class ScanItemAccumulator:
    """한 scan_id 동안 confirmed item들을 grid key 기준으로 누적.

    key: (row, col) 또는 SSS가 부여한 stable item_id (선택)
    """
    def __init__(self, scan_id: str):
        self.scan_id = scan_id
        self._confirmed: dict[tuple[int, int], AnalysisItem] = {}
        self._pending: dict[tuple[int, int], AnalysisItem] = {}

    def absorb(self, response: AnalysisResponse, frame_id: int) -> None:
        """SSS 응답의 confirmed/pending items를 grid key로 dedup하며 누적."""
        for item in response.confirmed_items:
            key = self._grid_key(item)
            self._confirmed[key] = item  # 가장 최근 confirmed가 win
            self._pending.pop(key, None)  # confirmed 되면 pending에서 제거
        for item in response.pending_items:
            key = self._grid_key(item)
            if key not in self._confirmed:
                self._pending[key] = item

    def to_final_response(self) -> AnalysisResponse:
        """scan 종료 시 누적분을 합쳐 BE forward용 응답 생성."""
        return AnalysisResponse(
            confirmed_items=list(self._confirmed.values()),
            pending_items=list(self._pending.values()),
            detected_item_count=len(self._confirmed) + len(self._pending),
            confirmed_count=len(self._confirmed),
            pending_count=len(self._pending),
            ...
        )

    @staticmethod
    def _grid_key(item: AnalysisItem) -> tuple[int, int]:
        # AnalysisItem에 row/col 필드 추가 필요 (3-2 참고)
        return (item.row, item.col)
```

### 3-2. AnalysisItem 모델 확장

SSS가 박스의 grid 좌표를 반환할 수 있도록 `AnalysisItem`에 `row` / `col` 필드 추가:

```python
class AnalysisItem(BaseModel):
    item_id: int
    barcode: str | None
    expiry_date: str | None
    read_success: bool
    read_method: str | None
    quantity: int
    row: int | None = None   # ★ 추가 (선반 위 격자 행)
    col: int | None = None   # ★ 추가 (선반 위 격자 열)
```

SSS 컨트랙트 변경 필요 → SSS 팀(enterprise) 협의 사항. row/col 반환 못 하면 **(item_id, barcode)** 조합을 grid key fallback으로 사용 가능.

### 3-3. scan_queue 흐름 변경

```
[기존]
scan_overview → SSS → AnalysisResponse → 그대로 BE forward
                                       → next_action에 따라 MOVE + retry 또는 종료

[제안]
scan_overview → SSS → AnalysisResponse
                       ↓
                ScanItemAccumulator.absorb()
                       ↓
                next_action 분기 (MOVE/retry → loop, FINISH → break)
                       ↓
              scan 종료 시:
                accumulator.to_final_response() → BE forward
```

### 3-4. Lifecycle

- 생성: `process_scan_queue` 진입 시 (scan_id 1개당 1 instance)
- 살아있는 동안: in-memory dict (DCA 컨테이너 내부)
- 소멸: scan 완료 (FINISH) 또는 timeout 발생 시 GC

→ Redis 같은 외부 store 불필요. scan_id가 짧은 라이프사이클(~수십 초)이라 in-memory 충분.

## 4. 영향 범위

| 파일 | 변경 |
|---|---|
| `edge/device_control_api/app/services/scan_accumulator.py` (신규) | `ScanItemAccumulator` 클래스 |
| `edge/device_control_api/app/models/analysis.py` | `AnalysisItem`에 `row` / `col` 필드 추가 |
| `edge/device_control_api/app/api/v1/scan_queue.py` | scan loop에 accumulator absorb 추가 + final forward 시 accumulator 응답 사용 |
| `edge/device_control_api/app/clients/analysis_server.py` | SSS 응답 파싱에 row/col 포함 (SSS 컨트랙트 후) |
| `edge/device_control_api/test/test_scan_accumulator.py` (신규) | 누적·dedup·timeout 테스트 |
| `docs/api/sss/external_api.md` | SSS 컨트랙트 row/col 필드 추가 명세 |

DCA 핵심 로직 변경 → 임베디드 팀 review + 통합 테스트 필수.

## 5. SSS 협의 사항

- **row / col 반환 가능 여부** — enterprise SSS API 변경 필요
- **stable item_id** — 같은 박스가 다음 호출에서 같은 item_id로 반환되는지 (현재는 호출별 순서대로 1, 2, 3, ...)
- **grid 좌표 원점** — 좌상단 (0, 0)? 좌하단? SSS 측 convention 명시 필요

SSS가 grid 좌표 못 반환하면 fallback:
- barcode 단독을 dedup key로 (단, barcode 인식 실패시 무효)
- (barcode, expiry_date) 조합

## 6. mock-on 환경 호환

현 mock (`_demo_mock_response`)은 `confirmed_items` / `items` 만 채우고 `row` / `col` 미설정.

accumulator 도입 시 mock 응답에도 row / col 부여:

```python
items = [
    AnalysisItem(
        item_id=i + 1,
        ...
        row=i // 2,   # demo v2 시나리오: 2x2 grid 가정 (현재 sections.yaml 2 sections이지만 시연 박스 4개)
        col=i % 2,
    )
    for i in range(count)
]
```

## 7. 검증 시나리오

PoC 검증:
1. SSS mock의 `_DEMO_COUNT_CYCLE`을 `[4, 3, 4]` 식으로 변경 (실제 박스 4 → retry로 3 발견 → 다시 retry로 4 발견)
2. 첫 호출 4 confirmed → accumulator 4
3. 두 번째 호출 3 confirmed (row/col 다름) → accumulator 7?
4. 만약 같은 row/col이면 union → accumulator 4 유지

mock 변경 + scan_queue 변경 + accumulator 도입까지 묶음.

## 8. 비예외 조건 (구현 시 주의)

- accumulator는 **scan_id 단위**이므로 동시 다중 scan 시 dict 격리
- timeout 시 미완료 accumulator GC 안 되면 메모리 누수 → context manager 또는 명시적 cleanup 필수
- BE는 final response 받을 때 detected_item_count가 accumulator 누적치인지, 마지막 SSS 호출치인지 명확히 받아야 함 (현재 BE의 reconcile 로직과 충돌하지 않게)

## 9. 시퀀스

```
Phase A — Design review (본 문서)
  ↓
Phase B — SSS 협의 (row/col 반환 가능 여부)
  ↓
Phase C — PoC 구현 (DCA 측만, mock 환경에서 검증)
  ↓
Phase D — SSS 컨트랙트 확정 + AnalysisItem 모델 확장
  ↓
Phase E — Production 통합 (scan_queue 변경 + 통합 테스트)
  ↓
Phase F — Playwright E2E (e2e/tests/test_06_partial_result_memory.py)
```

## 10. 관련 문서

- [`docs/api/sss/external_api.md`](../api/sss/external_api.md) — 현재 SSS 컨트랙트
- [`docs/adr/adr_039_sss_integration_strategy.md`](../adr/adr_039_sss_integration_strategy.md) — SSS 연동 결정
- [`edge/device_control_api/app/api/v1/scan_queue.py`](../../edge/device_control_api/app/api/v1/scan_queue.py) — 변경 대상 핵심 파일
- [`edge/device_control_api/app/models/analysis.py`](../../edge/device_control_api/app/models/analysis.py) — `AnalysisResponse` / `AnalysisItem`
