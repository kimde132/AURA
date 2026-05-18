# 05. 인프라 구성

## Jenkins CI/CD

### Jenkinsfile Stage 구성
```
Checkout              → GitLab에서 소스 체크아웃
                         (workspace: /var/jenkins_home/workspace/S14P31S302/)
Deploy Backend        → backend/** 변경 시 Docker 빌드+배포
Deploy Device Control → onpremise/embedded/device_control_api/** 변경 시
                         docker compose up -d --build device_control
Deploy Frontend       → frontend/** 변경 시 배포
Reload Infra          → infra/**, docker-compose.yml 변경 시
                         또는 수동 빌드(triggeredBy UserIdCause) 시
                         (infra 설정 파일 → /home/ubuntu/app/ 자동 cp 포함)
```

### 배포된 컨테이너 목록
```
backend          (app-backend)          — FastAPI 백엔드
device_control   (app-device_control)   — Device Control API (port 8001)
nginx            (aura-frontend)        — 리버스 프록시 + 프론트 서빙
mysql            (mysql:8)              — MySQL 8
mongodb          (mongo:6)              — MongoDB Replica Set rs0
redis            (redis:7-alpine)       — JWT blacklist, 알림 상태 캐시 (expiry/stock)
mosquitto        (eclipse-mosquitto)    — MQTT (TCP 1883, WebSocket 9001)
jenkins          (jenkins/jenkins:lts)  — CI/CD
prometheus       (prom/prometheus)      — 메트릭 수집
pushgateway      (prom/pushgateway)     — On-Premise 메트릭 Push
grafana          (grafana/grafana)      — 메트릭 시각화
```

### docker compose 직접 실행
```bash
# EC2에서 직접 실행 시 메인 compose 파일 경로 사용
sudo docker compose \
  -f /home/ubuntu/docker-compose.yml \
  up -d {서비스명}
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

### Jenkins 복구 주의사항 (볼륨 삭제 후)
```
docker compose down -v 실행 시 jenkins 볼륨도 삭제됨
→ 재설정 필요 항목:
  1. Jenkins 플러그인 재설치 (GitLab, Docker, Mattermost 등)
  2. GitLab credentials 재등록 (Username/Password)
  3. Mattermost webhook URL 재등록
  4. 파이프라인 재생성 또는 GitLab에서 재연결
  5. jenkins 컨테이너 내부 docker compose 재설치
  6. jenkins 그룹 GID=988로 docker.sock 권한 설정
     (hostgroup: jenkins, GID와 docker.sock GID 일치 필요)
```

## MQTT 브로커 (Mosquitto)
```
포트: 1883 (TCP), 9001 (WebSocket)
인증: username=s302, password=1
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
stock_status:{site_id}:{sku_id}:{section_id}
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
