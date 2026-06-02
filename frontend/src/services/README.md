# services/ — 도메인 워크플로우 합성 (도입 대기)

여러 `store` + `api` 를 묶어 도메인 비즈니스 로직을 합성하는 레이어입니다. 컴포넌트가 직접 여러 store/api 를 호출하면 복잡해질 때 `services/` 가 그 합성을 흡수합니다.

## 도입 트리거

- 컴포넌트가 직접 3+ store/api 를 호출하는 패턴이 반복될 때
- 도메인 횡단 흐름이 여러 곳에 중복될 때 (예: "보충 요청 → alert 갱신 + 토스트 + analytics 기록")
- Phase 6 socket fan-out 또는 Phase 7+ multi-store 합성 진입 시

## 예시

```js
// services/refillService.js
import { createRefillRequest } from '../api/inventoryApi.js';
import { alertsStore } from '../store/alertsStore.js';
import { toast } from '../components/common/toast.js';
import { t } from '../core/i18n/index.js';

export async function submitRefill(items) {
  await createRefillRequest(items);   // api
  alertsStore.refresh();              // store 1
  toast.show(t('refill.success'));    // 알림
  // analytics 기록 등 추가 합성 가능
}
```

컴포넌트는 `refillService.submitRefill(items)` 한 줄만 호출:
```js
// components/inventory/RefillRequestModal.js
import { submitRefill } from '../../services/refillService.js';
// ...
async function onSubmit() {
  await submitRefill(_state.items);   // 합성된 흐름 한 줄
  closeModal();
}
```

## 현재 상태 (MVP)

도메인 합성 케이스가 단순 (컴포넌트 → api 직접 호출 → 토스트) 라 `services/` 도입이 불필요합니다. 시연 종료 시점에 합성 패턴 0건 (코드 grep 검증).

## 관련 문서

- pending §3.27 (2026-06-02 종결 — MVP 도입 불요 확인, 방향성 보존)
- post_mvp_backlog #39 (도입 트리거 정리)
