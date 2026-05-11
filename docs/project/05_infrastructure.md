# 05. 인프라 구성

## Jenkins CI/CD

### Jenkinsfile Stage 구성
```
Checkout       → GitLab에서 소스 체크아웃
Deploy Backend → backend/** 변경 시 Docker 빌드+배포
Deploy Frontend → frontend/** 변경 시 배포
Reload Infra   → infra/**, docker-compose.yml 변경 시
                  또는 수동 빌드(triggeredBy UserIdCause) 시
```

### 주의사항
```
--no-recreate 옵션 사용 중
→ 설정 변경 시 컨테이너 수동 재시작 필요
  docker stop {name} && docker rm {name}
  docker compose up -d {name}

.env 변경 시
→ docker restart 안 됨 (환경변수 미반영)
→ 컨테이너 재생성 필요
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
const socket = io("https://k14s302.p.ssafy.io", {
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
UTC 00:05 → check_stock_alerts (재고 상태 체크)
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
stock_status:{site_id}:{sku_id}:{slot_id}
```

## MongoDB Replica Set
```bash
# 초기화 (볼륨 삭제 후)
docker exec -it mongodb mongosh -u admin -p {pw} \
  --authenticationDatabase admin \
  --eval "rs.initiate({_id:'rs0',members:[{_id:0,host:'mongodb:27017'}]})"

# 인덱스 생성
sudo docker cp infra/mongodb/init-indexes.js mongodb:/tmp/
docker exec -it mongodb mongosh -u admin -p {pw} \
  --authenticationDatabase admin /tmp/init-indexes.js
```

## Prometheus 메트릭
```
현재: /metrics 404 (미구현)
Pushgateway: 9091 포트 (On-Premise 장비용)
```
