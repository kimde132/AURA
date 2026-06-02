# types/ — JSDoc @typedef 모음 (도입 대기)

JavaScript 는 dynamic typed 이지만, JSDoc `@typedef` 로 도메인 객체 구조를 명시하면 IDE 자동완성·오타 검출이 강화됩니다. TypeScript 없이도 IDE 검증을 살릴 수 있는 가벼운 단계입니다.

## 도입 트리거

- 새 도메인 객체가 자주 추가될 때
- IDE 자동완성·오타 검출을 강화하고 싶을 때
- TypeScript 마이그레이션 전 단계 (`@typedef` 를 그대로 `.ts` 인터페이스로 변환 가능)

## 예시

```js
// types/inventory.js
/**
 * @typedef {Object} SkuRow
 * @property {string} skuId
 * @property {string} displayName
 * @property {number} currentQty
 * @property {'normal'|'watch'|'warning'|'critical'|'out_of_stock'|'overstock'} stockStatus
 * @property {string} sectionName
 * @property {string} zoneId
 */
```

사용처:
```js
// components/inventory/SkuListPage.js
import './types/inventory.js';   // typedef 로드 (런타임 영향 0)

function renderSku(/** @type {SkuRow} */ sku) {
  sku.skuId            // IDE 자동완성 ✅
  sku.stockStatus      // enum 값 자동완성 ✅
  sku.unknownField     // IDE 오타 경고 ⚠️
}
```

## 관련 문서

- pending §3.27 (2026-06-02 종결 — MVP 도입 불요 확인, 방향성 보존)
- post_mvp_backlog #39 (도입 트리거 정리)
