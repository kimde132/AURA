# Chart 전략 문서 (MVP / Post-MVP)

> **문서 목적**: 프론트엔드 시각화에 어떤 라이브러리를 쓸지, 멘토님이 회의에서 제안한 두 패턴(단순 통계 / 계층형 드릴다운+Blinking)을 어떻게 우리 아키텍처에 녹일지 한 곳에 정리한다.
>
> **연관 문서**: [architecture_plan.md](architecture_plan.md), [bk_agent_working.md](../bk_agent_working.md), [role_based_ia.md](../specs/role_based_ia.md)
>
> **작성일**: 2026-05-03

---

## 1. 후보 라이브러리 한 줄 요약

| 라이브러리 | 한 줄 정의 | 번들 크기 | 학습 곡선 |
|---|---|---|---|
| **Chart.js** | 9종의 표준 차트(line/bar/pie/doughnut/radar/polarArea/bubble/scatter/mixed)를 Canvas 위에 그리는 가벼운 라이브러리. API 직관적, 학습 1시간 | ~70KB | 낮음 |
| **ECharts (Apache)** | 50+ 차트(line/bar 외에 heatmap/geo/sankey/treemap/parallel/sunburst/streaming 등)를 갖춘 풀스펙 시각화 엔진. 옵션 객체 방대 | ~500KB+ (custom build로 ~150KB까지 축소 가능) | 중간~높음 |
| **D3.js** | 차트 라이브러리가 아니라 **SVG/Canvas에 데이터를 바인딩하는 저수준 toolkit**. 트리 다이어그램, 네트워크 그래프, Zoomable Icicle, Sunburst 등 "내 마음대로 그리고 싶을 때" 사용 | ~280KB (tree-shaking으로 50~70KB까지 축소 가능) | 높음 |

---

## 2. 우리 프로젝트의 실제 차트 요구사항

11개 와이어프레임 + 데이터 명세서를 기준으로 차트가 들어가야 하는 자리를 모두 식별:

| 페이지 | 차트/시각화 요구 | 적합도 | 라이브러리 권장 |
|---|---|---|---|
| 01 Dashboard | KPI 델타 표시 (`+5`, `-3`) | 차트 불필요. HTML + Bootstrap badge | – |
| 01 Dashboard | Top Inbound/Outbound SKU 가로 막대 | 표준 bar chart | **Chart.js** |
| 01 Dashboard | (선택) 작은 sparkline 트렌드 | 표준 line | **Chart.js** |
| 03 Inventory SKU Detail | 수량 변화 trend chart | 표준 line | **Chart.js** |
| 04~06 Zone Layout | 2D 공간 배치 (사각형 Section) | 차트가 아님. SVG 또는 Konva.js | – |
| 07 Validity Tracking | D-day 목록 (수치/뱃지 위주) | 차트 불필요 | – |
| 10 Operational Stats | Top 3 (in/out/shortage/expiry) 가로 막대 | 표준 bar | **Chart.js** |
| 10 Operational Stats | 입출고 흐름 (기간별) | 표준 bar/area | **Chart.js** |
| 10 Operational Stats | 재고 소진 라인 차트 | 표준 line | **Chart.js** |
| 11 AI Monitoring Console | 지연/FPS 시계열 (1~5초 폴링) | 표준 line | **Chart.js** |
| 11 AI Monitoring Console | OCR 신뢰도 분포 | 표준 histogram (bar로 대체) | **Chart.js** |
| (Post-MVP 후보) | Zone 혼잡도 Heatmap | 비표준. Chart.js 코어는 미지원이나 `chartjs-chart-matrix` 플러그인으로 대응 가능 | **Chart.js + matrix plugin** / ECharts / D3.js |
| (Post-MVP 후보) | 계층형 Zoomable Icicle / Sunburst | 비표준. Chart.js로는 사실상 구현 불가 (자세히는 §5.1) | **D3.js** (멘토 추천) 또는 **ECharts** sunburst |

**관찰**: MVP에서 들어갈 모든 차트가 Chart.js의 표준 9종으로 커버된다. 비표준 시각화는 모두 Post-MVP 후보 영역.

---

## 3. 번들 vs 기능 매트릭스

```
                실제 필요 기능
                ┌──────────────────────────────────┐
                │  표준 차트만   │ heatmap/sunburst │
                │  (MVP)         │ (Post-MVP 후보)  │
   ┌────────────┼────────────────┼──────────────────┤
   │ Chart.js   │   ✅ 70KB      │   ❌ 미지원      │
   │  (가볍)    │                │                  │
   ├────────────┼────────────────┼──────────────────┤
   │ ECharts    │   ✅ but 500KB │   ✅ 풀지원      │
   │  (풀스펙)  │   (오버킬)     │                  │
   ├────────────┼────────────────┼──────────────────┤
   │ D3.js      │   ✅ but 작성  │   ✅ 자유도 ↑   │
   │  (toolkit) │   비용 큼      │                  │
   └────────────┴────────────────┴──────────────────┘
```

> **보충**: 위 매트릭스의 Chart.js "❌ 미지원" 칸은 **Sunburst / Zoomable Icicle 한정**. Heatmap은 `chartjs-chart-matrix` 플러그인(~10KB, 활발 유지보수)으로 Chart.js에서도 가능. D3 권장 차트별 정밀 매핑은 [§5.1](#51-d3-권장-시각화-vs-chartjs-플러그인-생태계) 참조.

→ MVP에는 Chart.js가 명확한 답. Post-MVP에서 비표준 시각화가 "정말 필요해지면" D3 또는 ECharts 추가.

---

## 4. MVP 결정: Chart.js 단일 채택

### 4.1 채택 근거

1. **번들 크기 7배 차이** (70KB vs 500KB). SPA 초기 로딩에 유의미.
2. **MVP 차트 요구사항 100% 커버** (위 §2 매트릭스 참조)
3. **멘토님 추천과 일치** — "바닐라 JS와 가장 궁합 좋다, Chart.js만 써도 충분하다"
4. **학습 곡선 ↓** — 팀원 누구나 1시간 안에 차트 추가 가능
5. **MVP 일정 빠듯함** (마감 이번 주) — 새 라이브러리 학습 비용 최소화 필수

### 4.2 명세서(ECharts 명시) 대비 deviation 처리

페이먼트 인앱 명세서 §기술스택에는 "ECharts (실시간 KPI 시각화)"로 적혀 있으나:

- **명세서 표기는 가이드성** (멘토님도 "강제 명령은 아니다"라고 명시)
- **MVP 일정 + 실제 차트 요구사항 분석 결과 Chart.js로 충분**하다는 객관적 근거 제시 가능
- **architecture_plan.md §1.1에 deviation 사유를 한 단락으로 정식 기록**해 사후 감사 대응

### 4.3 도입 시점

Phase 5 (Inventory + dashboard 등 도메인 4파일 보일러플레이트가 어느 정도 자리잡은 후). 이유: 빈 차트 자리만 일단 두고, 나중에 일괄 채우는 게 디자인 일관성이 좋음.

---

## 5. Post-MVP 검토 항목

MVP 끝나고 Post-MVP(2026-05-21 마감) 단계에서 다음을 재검토:

| 후보 시각화 | 필요성 | 라이브러리 후보 | 비고 |
|---|---|---|---|
| Zone 혼잡도 Heatmap | Operational Stats 페이지에서 운영자 의사결정에 도움 가능 | **Chart.js + `chartjs-chart-matrix`** (1순위) / ECharts heatmap / D3 | Chart.js 코어는 미지원이나 matrix 플러그인(~10KB, 활발 유지보수)으로 충분히 대응 가능 — D3 도입 사유로 보기 어려움 |
| 계층형 Zoomable Icicle / Sunburst | 멘토 추천. "1창고 > Zone A > Section 1" 구조를 한 화면에 시각화 | D3.js (멘토 추천) 또는 ECharts sunburst | MVP에서는 §6의 CSS Blinking 뱃지로 같은 UX를 사이드바에 녹임 |
| 카메라 위치 / Zone 평면도 정밀 시각화 | Zone Detail 페이지 강화 | Konva.js (캔버스 인터랙션) 또는 SVG | 별도 검토 |

**의사결정 원칙**: MVP 시연/회고에서 "이 시각화가 정말 의사결정에 도움이 된다"는 피드백이 나온 항목만 추가. 추측으로 미리 의존성 추가하지 않음.

### 5.1 D3 권장 시각화 vs Chart.js 플러그인 생태계

§5에서 거론한 Post-MVP 후보 시각화에 대해 "Chart.js 플러그인으로 대체 가능한가"를 정밀 매핑한 결과:

| D3 권장 차트 | Chart.js 대체 수단 | 평가 |
|---|---|---|
| **Zoomable Icicle** | 전용 플러그인 **없음**. `chartjs-plugin-zoom`은 일반 pan/zoom용이라 계층 줌과는 다름 | ❌ **불가** |
| **Sunburst** | 커뮤니티 `chartjs-chart-sunburst` 존재하나 **Chart.js 2.7.3 시절 코드**, ★1~3, 드릴다운 미지원, 사실상 방치 | ❌ **사실상 불가** |
| **Heatmap** | `chartjs-chart-matrix` (활발 유지보수, ~10KB) | ✅ **가능** |
| *(대체) Treemap* | `chartjs-chart-treemap` | ⚠️ Sunburst의 사각 버전 (시각 임팩트 ↓) |
| *(대체) Tree / Dendrogram* | `chartjs-chart-graph` (내부 d3-hierarchy 사용) | ⚠️ 정적 트리 OK, **줌 애니메이션 ✗** |

**핵심 결론**: 멘토님이 강조하신 **"한 캔버스 안에서 줌 드릴다운"하는 Zoomable Icicle / Sunburst UX는 Chart.js로 동등 구현 불가**. 단 Heatmap은 플러그인으로 충분히 대응 가능.

### 5.2 의사결정 프레임 — D3 도입 여부는 두 개념을 분리해야 함

멘토님 발언에는 두 가지가 묶여 있는데, **분리해서 검토**해야 한다:

| 개념 | 정체 | 라이브러리 의존성 |
|---|---|---|
| **(a) "숨은 위험을 깜빡임으로 노출 + 클릭해 파고들기" UX** | 멘토님의 **핵심 의도** (UX 패턴) | 라이브러리 무관 — **CSS만으로 100% 구현 가능** |
| **(b) Zoomable Icicle / Sunburst** | 위 UX를 한 캔버스에서 줌 애니메이션으로 표현하는 **시각화 기법** | **D3.js 필요** (시각 임팩트 차원) |

→ MVP 단계에서 **(a)는 §6, §7의 CSS Blinking + `scopeStatusStore`로 이미 100% 충족**.
→ Post-MVP에서 **(b)를 추가할지 여부는 한 가지 질문으로 결정**: *"전체 계층을 한 화면에서 줌으로 둘러보는 별도 오버뷰 페이지가 의사결정에 정말 도움이 되는가?"*

### 5.3 의사결정 분기

| 시나리오 | 결정 |
|---|---|
| **(a)만 충족하면 충분** (사이드바 깜빡임 + 기존 페이지 이동으로 OK) | **Chart.js + CSS가 최종 답. D3 영원히 도입하지 않음** |
| **(a) + (b) 둘 다 필요** (오버뷰 페이지에서 한눈에 보기가 진짜 필요) | **Post-MVP에 별도 "Visual Overview" 페이지 한정으로 D3 추가** ([§9 Pattern C](#9-drill-down-패턴-비교-사용자-질문에-대한-답)) |

**판단 시점**: MVP 시연 회고에서 멘토/사용자 피드백으로 결정. 추측만으로 미리 D3 의존성 추가하지 않음.

---

## 6. 멘토 핵심 아이디어: 신호등 + Blinking 패턴

### 6.1 멘토 발언 정리

> "1창고 전체 재고율은 정상(초록)인데, 그 안의 '구석 선반 A'에 있는 타이레놀만 다 떨어져서 위험(빨강) 상태일 수 있다. 상위 메뉴인 '1창고' 아이콘 자체는 초록색이지만, 그 옆에 빨간색 점이 반짝반짝 빛나게(Blinking) 만들어, 관리자가 '어? 1창고 전체는 괜찮은데 왜 빨간 불이 깜빡이지?' 하고 클릭해 하위 계층으로 내려가면 숨어있던 빨강을 찾는다."

### 6.2 우리 IA와의 자연스러운 매핑

[role_based_ia.md §2](../specs/role_based_ia.md)의 데이터 계층:

```
고객사
└─ 지점
   └─ 창고
      └─ Zone
         └─ Section
```

이 계층이 그대로 사이드바 또는 ScopeSelector에 표시된다. 즉 멘토가 말한 "트리 드릴다운"이 우리 사이드바와 동일한 구조.

### 6.3 D3.js 없이 구현 가능한 이유

멘토님의 핵심 의도는 **"숨은 위험을 노출하는 UX"**이지, **"화려한 트리 차트"**가 아니다.
같은 UX를:
- D3.js Zoomable Icicle로 구현하면 → 시각적으로 멋지지만 새 페이지 + 새 라이브러리 + 학습 비용
- **CSS Blinking 뱃지로 구현하면** → 사이드바에 빨간 점 깜빡, 클릭하면 기존 페이지로 이동. 라이브러리 0개, CSS 10줄

**MVP 일정에서는 후자가 압도적으로 유리.** 그리고 §7에서 보듯, **데이터 모델은 store에 정식으로 들어가므로 Post-MVP D3 시각화로 업그레이드할 때 store 코드는 그대로 재사용된다.**

---

## 7. CSS Blinking 뱃지 + `scopeStatusStore` 상세 설계

### 7.1 데이터 모델 (derived store)

```js
// src/store/scopeStatusStore.js
//
// 역할: alertsStore + zoneStore + inventoryStore 데이터를 합쳐
//       계층(고객사 > 지점 > 창고 > Zone > Section)별 상태를 자동 계산하는
//       파생(derived) 스토어. 페이지/사이드바/Dashboard 어디서나 재사용.

import { createStore } from '../core/createStore.js';
import { alertsStore } from './alertsStore.js';
import { zoneStore } from './zoneStore.js';
import { inventoryStore } from './inventoryStore.js';

const store = createStore({
  // 키는 scope id (warehouseId / zoneId / sectionId)
  // 값: { status, hasNestedAlert, alertCount, criticalCount }
  scopeStatus: {},
});

function recompute() {
  const alerts = alertsStore.getState().list ?? [];
  const zones = zoneStore.getState().list ?? [];
  const inventory = inventoryStore.getState().list ?? [];
  const result = rollUpStatus(zones, inventory, alerts);
  store.setState({ scopeStatus: result });
}

// 본인 status는 정상이지만 자식 중 critical이 있으면 hasNestedAlert = true
function rollUpStatus(zones, inventory, alerts) {
  // 1) section 단위: 본인 alerts/inventory의 status 집계
  // 2) zone 단위: 본인 + 하위 sections roll-up
  // 3) warehouse 단위: 본인 + 하위 zones roll-up
  // 결과: { [warehouseId]: { status: 'green', hasNestedAlert: true, alertCount: 3 }, ... }
  // ...구현 생략 (Phase 5에서 작성)
}

alertsStore.subscribe(recompute);
zoneStore.subscribe(recompute);
inventoryStore.subscribe(recompute);

export const scopeStatusStore = {
  subscribe: store.subscribe,
  getState: store.getState,
};
```

### 7.2 사이드바 통합 (CSS 뱃지)

```js
// src/components/common/Sidebar.js (관련 부분만)
//
// scopeStatus.hasNestedAlert가 true면 부모 메뉴 옆에 빨간 점이 깜빡인다.
// 본인이 critical이면 정적으로 빨간색 표시.

import { scopeStatusStore } from '../../store/scopeStatusStore.js';

function renderWarehouseNavItem(warehouse) {
  const { scopeStatus } = scopeStatusStore.getState();
  const status = scopeStatus[warehouse.id];
  const isOwnCritical = status?.status === 'critical';
  const showBlink = !isOwnCritical && status?.hasNestedAlert;

  return `
    <a href="#zone?warehouse=${warehouse.id}"
       class="nav-link position-relative ${isOwnCritical ? 'text-danger fw-bold' : ''}">
      <span class="material-symbols-outlined">warehouse</span>
      ${warehouse.name}
      ${showBlink
        ? `<span class="badge bg-danger rounded-pill blink-dot position-absolute top-0 start-100 translate-middle">
             ${status.alertCount}
           </span>`
        : ''}
    </a>
  `;
}
```

### 7.3 CSS 애니메이션

```css
/* src/index.css */

@keyframes blink {
  0%, 100% { opacity: 1; transform: scale(1); }
  50%      { opacity: 0.4; transform: scale(0.85); }
}

.blink-dot {
  animation: blink 1.2s ease-in-out infinite;
  /* 시각 강조용 그림자 */
  box-shadow: 0 0 0 3px rgba(220, 53, 69, 0.2);
}

/* 사용자가 prefers-reduced-motion 설정이면 깜빡임 제거 */
@media (prefers-reduced-motion: reduce) {
  .blink-dot { animation: none; }
}
```

### 7.4 이 패턴의 가치 (꼭 멘토에게 어필할 것)

- **D3.js 도입 없이도 멘토 의도(숨은 위험 노출 UX)를 100% 달성**한다
- **데이터 계산 로직은 정식 store 계층(`scopeStatusStore`)에 들어간다** — 이 부분이 중요
- **Post-MVP에서 D3.js 트리 시각화로 업그레이드할 때, 같은 store 데이터를 그대로 시각화 컴포넌트에 연결**하면 끝. 데이터 코드 재작성 0
- 즉 MVP는 **단순 CSS 뱃지로 빠르게 출시**, Post-MVP는 **시각적 화려함 보강**, 양쪽 모두 같은 데이터 인프라 위에서 동작

---

## 8. 멘토 미팅 발표 멘트 (내일 사용용)

> "대표님이 저번 회의에서 말씀해 주신 **'트리 드릴다운 + 반짝임(Blinking) 알림'** 아이디어가 숨은 결품을 찾는 데 아주 훌륭한 UX라고 팀 내부에서도 판단했습니다.
>
> 다만 **MVP 마감(이번 주)** 까지 시간이 촉박하여, 복잡한 D3.js 트리 차트를 새로 그리기보다는 **사이드바의 '조직도 내비게이션'에 이 아이디어를 녹이려고 합니다.**
>
> 사이드바 메뉴(예: 광주 지점 > 1창고 > Zone A)에서 하위 섹션에 '재고 부족(빨강)' 품목이 발생하면, 상위 메뉴인 '1창고' 옆에 **빨간색 알림 뱃지(Badge)가 깜빡이도록(Blinking 애니메이션) CSS로 구현**하겠습니다. 클릭해 들어가면 상세 대시보드에서 해당 결품을 바로 확인할 수 있게 설계했습니다.
>
> 중요한 건 **이 뱃지가 단순 UI 트릭이 아니라**, `scopeStatusStore`라는 정식 derived store에서 alerts / zone / inventory 데이터를 합쳐 계층별 상태를 계산한 결과를 시각화하는 구조라는 점입니다.
>
> 이렇게 해두면 **Post-MVP 단계(5월 21일까지)에서 Zoomable Icicle 같은 D3.js 트리 차트를 추가**할 때 같은 store 데이터를 그대로 시각화 컴포넌트에 연결하면 됩니다. **MVP에서 데이터 인프라를 미리 깔아두고, Post-MVP에서 시각적 강화만 하는 구조**입니다."

---

## 9. Drill-down 패턴 비교 (사용자 질문에 대한 답)

> 사용자 질문: "각 drill down 마다 페이지가 다를텐데 (적어도 레이아웃이 다름) 그렇다면 트리형태로 줌, 커스텀을 어떻게 한다는거지?"

### Pattern A — 페이지 네비게이션 (현재 우리 MVP 방식)

```
Zone Overview Page    →  click  →  Zone Detail Page    →  click  →  Section Detail Page
(전체 Zone 카드 그리드)            (선택 Zone의 2D Layout)            (Section의 SKU/이벤트 리스트)
```

- 각 페이지가 별도 라우트, 별도 레이아웃
- 브라우저 history 활용, URL로 깊은 링크 가능
- ✅ 우리 11 와이어프레임이 이 방식 (04, 05, 06번)
- ✅ MVP에 적합

### Pattern B — 단일 시각화 안에서 줌 (D3 Zoomable Icicle / Sunburst)

```
[하나의 큰 차트 컴포넌트]
└─ 클릭 시 같은 캔버스 안에서 자식 계층으로 줌 인 애니메이션
└─ 페이지 이동 없이 데이터 subset만 교체
```

- "트리 차트 자체가 내비게이션" — 같은 컴포넌트에서 모든 깊이를 표현
- D3.js 작성 자유도 ↑, 시각적 임팩트 ↑
- ❌ MVP에 부적합 (학습+작성 비용)
- ❌ 우리 페이지들이 "선택 후 별도 레이아웃"을 요구하므로 단독으로는 부족

### Pattern C — 하이브리드 (Post-MVP 권장)

```
[새 페이지 추가] "Visual Overview"
└─ 전체 계층(고객사 > 지점 > 창고 > Zone > Section)을 한 화면에 시각화
   - 색상으로 상태 표현 (초록/노랑/빨강)
   - Zoomable Icicle 또는 Sunburst로 한눈에 파악
└─ leaf 클릭 시 → 기존 ZoneDetail 또는 SectionDetail 페이지로 navigate
```

- **별도 "오버뷰 시각화 페이지"를 추가**하고, 거기서 전체 한눈에 본 후 자세히 보기는 기존 detail 페이지로 이동
- 사용자 직감대로 진행
- D3.js 또는 ECharts sunburst 도입
- 기존 detail 페이지는 그대로 재사용 → 작업 낭비 없음
- ✅ Post-MVP 권장 시점

### MVP에서 우리가 가는 길 (요약)

1. **MVP**: Pattern A (페이지 내비게이션) + 사이드바 CSS Blinking 뱃지로 "숨은 위험" UX 추가 (`scopeStatusStore`)
2. **Post-MVP**: Pattern C 하이브리드. 새 "Visual Overview" 페이지에 D3.js 또는 ECharts sunburst 추가. 데이터는 `scopeStatusStore` 그대로 재사용
3. **결론**: Chart.js 위에 D3 또는 ECharts를 추가로 얹는 그림. 혼용 단점(번들 +α)은 그 시점에 1개 페이지 한정으로 발생하므로 감수 가능

---

## 10. 결정 요약 (architecture_plan.md §1, §9에 동기화)

| 항목 | 결정 | 시점 |
|---|---|---|
| MVP 차트 라이브러리 | **Chart.js 단일** | 2026-05-03 확정 |
| Post-MVP 시각화 라이브러리 | 미정 (D3.js vs ECharts), 실제 필요할 때 결정 | Post-MVP 단계 |
| 신호등 + Blinking | **CSS + `scopeStatusStore` derived store** | MVP Phase 2 (사이드바) + Phase 5 (스토어 활성화) |
| Drill-down 구조 | MVP는 Pattern A (페이지 네비게이션), Post-MVP는 Pattern C 하이브리드(별도 오버뷰 페이지 추가) | – |
| 멘토 미팅 발표 | §8 멘트 사용, "데이터 인프라는 MVP에 깔고 시각적 강화는 Post-MVP에" 메시지 강조 | 내일 |
