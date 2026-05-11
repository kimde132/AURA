# Socket.io 연동 가이드 (프론트엔드)

> 작성 기준: 2026-05-07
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

**alert_type 목록**

| alert_type | 설명 |
|---|---|
| `expiry_warning` | 유통기한 임박 (30일 이내) |
| `expiry_critical` | 유통기한 위험 (7일 이내) |
| `stock_low` | 재고 1~2개 이하 |
| `stock_shortage` | 안전재고 이하 |
| `stock_empty` | 재고 소진 |
| `fefo_violation` | FEFO 위반 감지 |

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
