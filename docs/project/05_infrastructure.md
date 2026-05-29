# 05. 인프라 구성

## 배포 컨테이너 목록

| 서비스 | 이미지 | 비고 |
|---|---|---|
| backend | (로컬 빌드) | FastAPI 백엔드 |
| device_control | (로컬 빌드) | Device Control API (port 8001) |
| nginx | aura-frontend | 리버스 프록시 + 프론트 서빙 |
| mysql | mysql:8.0 | MySQL 8 LTS |
| mongodb | mongo:6 | MongoDB Replica Set `rs0` |
| redis | redis:7-alpine | JWT blacklist, 알림 상태 캐시 |
| mosquitto | eclipse-mosquitto | MQTT (TCP 1883, WebSocket 9001) |
| pushgateway | prom/pushgateway | On-Premise 메트릭 Push |

> Prometheus / Grafana 는 `docker-compose.yml` 에 주석으로 보존 (필요 시 활성화).

## docker compose 직접 실행

```bash
# 운영 compose
sudo docker compose -f docker-compose.yml up -d

# 로컬 검증용 (인프라 4개만)
docker compose -f infra/docker-compose.local.yml up -d
```

## 주의사항

```
--no-recreate 옵션 사용 시
  → 설정 변경 시 컨테이너 수동 재시작 필요
    docker stop {name} && docker rm {name}
    docker compose up -d {name}

.env 변경 시
  → docker restart 안 됨 (환경변수 미반영)
  → 컨테이너 재생성 필요
```

## MQTT 브로커 (Mosquitto)

```
포트: 1883 (TCP), 9001 (WebSocket)
인증: .env 의 MQTT_USERNAME / MQTT_PASSWORD 로 설정
설정: infra/mosquitto/mosquitto.conf

Device Control API → Jetson
  plotter/cmd (QoS 1, publish)
  plotter/res (QoS 1, subscribe)
```

## Socket.io + Change Stream

### 구조

```
MongoDB Change Stream (3개 컬렉션 구독)
  inventory_events (insert) → "inventory_update" emit
  batches (update/insert)   → "inventory_update" emit
  alerts (insert)           → "alert" emit

Socket.io Room
  site_{site_id} 기준 room join
  connect 시 auth.site_id로 자동 join
```

### 프론트 연결

```javascript
const socket = io("<your-backend-origin>", {
  auth: { site_id: "site-001" },
  path: "/socket.io/",
  transports: ["polling", "websocket"],
});

socket.on("inventory_update", (data) => { ... });
socket.on("alert", (data) => { ... });
```

## 알림 스케줄러 (APScheduler)

### 스케줄

```
UTC 00:00 → check_expiry_alerts (유통기한 체크)
UTC 00:05 → check_stock_alerts  (재고 상태 체크)
```

### 동작 방식

```
1. site별 timezone 기준 today 계산
2. batches 컬렉션 전체 조회
3. SKU별 warning_days/critical_days 적용
   (NULL이면 alert_settings 기본값 사용)
4. Redis 이전 상태와 비교
5. 상태 변화 시에만 alerts insert
6. Change Stream이 insert 감지 → Socket.io emit
```

### Redis 상태 키

```
expiry_status:{site_id}:{sku_id}:{batch_id}
stock_status:{site_id}:{sku_id}:{section_id}
```

## MongoDB Replica Set

```bash
# 초기화 (볼륨 삭제 후)
docker exec -it mongodb mongosh -u admin -p $MONGO_INITDB_ROOT_PASSWORD \
  --authenticationDatabase admin \
  --eval "rs.initiate({_id:'rs0',members:[{_id:0,host:'mongodb:27017'}]})"

# 인덱스 생성
sudo docker cp infra/mongodb/init-indexes.js mongodb:/tmp/
docker exec -it mongodb mongosh -u admin -p $MONGO_INITDB_ROOT_PASSWORD \
  --authenticationDatabase admin /tmp/init-indexes.js
```

## CI/CD

인수자 자율 선택. 본 저장소는 plain `docker-compose.yml` + (선택) 호스트 측 deploy script 기반.
GitHub Actions / GitLab CI / 직접 SSH deploy 어느 쪽으로도 통합 가능.

## Prometheus 메트릭

```
현재: backend /metrics 미구현
Pushgateway: 9091 포트 (On-Premise 장비용)
```
