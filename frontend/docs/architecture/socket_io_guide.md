# Socket.io 연동 가이드 (프론트엔드)

> 작성 기준: 2026-05-07
> 갱신: 2026-05-16 — alert_type 목록을 backend 실제 emit enum 7종과 정합. 이전 6종(`stock_low` / `stock_shortage` / `stock_empty`)은 초안 단계 표기로 실제 코드에 존재하지 않아 제거.
> 대상: 프론트엔드 개발자

---

## 설치

```bash
npm install socket.io-client
```

---

## 연결

```javascript
import { io } from "socket.io-client";

const socket = io("https://k14s302.p.ssafy.io", {
  auth: {
    site_id: "site-001"   // 로그인 후 사용자의 site_id
  },
  path: "/socket.io/",
  transports: ["polling", "websocket"],
});
```

> `site_id`를 기반으로 자동으로 해당 사이트의 room에 join된다.
> 다른 사이트의 이벤트는 수신되지 않는다.

---

## 이벤트 목록

### inventory_update
재고 변동 시 수신된다.

```javascript
socket.on("inventory_update", (data) => {
  console.log(data.type);  // "inventory_event" | "batches"
  console.log(data.data);  // MongoDB 도큐먼트
});
```

**data.type 목록**

| type | 설명 | 갱신 대상 |
|---|---|---|
| `inventory_event` | 피킹/입고 이벤트 발생 | 재고 이력, 대시보드 KPI |
| `batches` | 배치 수량 변동 | 재고 현황 테이블, 배치 목록 |

---

### alert
알림 발생 시 수신된다.

```javascript
socket.on("alert", (data) => {
  console.log(data.type);  // "alert"
  console.log(data.data);  // 알림 도큐먼트
});
```

**alert_type 목록 (backend `alert_jobs.py` + `internal_service.py` 실제 emit 기준)**

| alert_type | severity | 발사 조건 | 발사 위치 |
|---|---|---|---|
| `stock_warning` | warning | stockStatus warning (0.20 ≤ rate < 0.70) | `alert_jobs.py:282` |
| `stock_critical` | critical | stockStatus critical (0 < rate < 0.20) | `alert_jobs.py:283` |
| `out_of_stock` | critical | stockStatus out_of_stock (qty == 0) | `alert_jobs.py:284` |
| `stock_overstock` | info | stockStatus overstock (rate > 1.05) | `alert_jobs.py:285` |
| `expiry_warning` | warning | 유통기한 30일 이내 | `alert_jobs.py:224` |
| `expiry_critical` | critical | 유통기한 7일 이내 | `alert_jobs.py:222` |
| `fefo_violation` | warning | FEFO 위반 감지 (실시간 scan 결과) | `internal_service.py:427` |

**참고**:

- `severity` 는 alert document 자체 필드. frontend는 toast popup 띄울지 여부를 `severity === 'critical'` 기준으로 분기하는 패턴 권장.
- `device_issue` / `abnormal_access` 는 frontend Alert Settings 카테고리에는 존재하지만 backend가 현재 발사하지 않음. 향후 enum 추가 시 본 표 갱신.
- 알림 중복 방지는 Redis 이전 상태와 비교하여 상태 전이 시점에만 발사 (`07_decisions §알림 발송 조건`).

---

## 연결 상태 관리

```javascript
socket.on("connect", () => {
  console.log("연결됨:", socket.id);
});

socket.on("disconnect", (reason) => {
  console.log("연결 해제:", reason);
  // socket.io-client가 자동으로 재연결 시도함
});

socket.on("connect_error", (err) => {
  console.error("연결 오류:", err.message);
});
```

---

## 전체 예제

```javascript
import { io } from "socket.io-client";
import { getUser } from "./store";  // 로그인된 사용자 정보

const user = getUser();

const socket = io("https://k14s302.p.ssafy.io", {
  auth: { site_id: user.site_id },
  path: "/socket.io/",
  transports: ["polling", "websocket"],
});

// 재고 변동 → 대시보드 갱신
socket.on("inventory_update", (data) => {
  if (data.type === "inventory_event") {
    refreshDashboard();
    refreshInventoryTable();
  }
  if (data.type === "batches") {
    refreshInventoryTable();
  }
});

// 알림 → 알림 센터 Push
socket.on("alert", (data) => {
  showNotification(data.data);
  refreshAlertCenter();
});

// 앱 종료 시 연결 해제
window.addEventListener("beforeunload", () => {
  socket.disconnect();
});
```

---

## 참고

- 자동 재연결: socket.io-client가 기본으로 처리
- nginx `/socket.io/` 경로 이미 설정 완료
- CORS 허용 완료
