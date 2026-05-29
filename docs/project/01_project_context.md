# 01. 프로젝트 컨텍스트

## 프로젝트 개요

- **프로젝트명**: AURA (AI 비전 기반 지능형 재고 자율 운영 시스템)
- **도메인**: 병원/물류 창고 재고 관리
- **목적**: AI 카메라로 재고 자동 스캔 → 실시간 재고 현황 제공

## 기술 스택

```
Backend
  Python 3.11 + FastAPI 0.115+
  Motor 3.6+ (MongoDB 비동기)
  SQLAlchemy 2.0+ async + aiomysql (MySQL)
  redis[hiredis] 5.0+
  python-socketio[asyncio] 5.11.4
  APScheduler 3.10.4
  passlib[bcrypt]==1.7.4 + bcrypt==4.0.1
  python-jose (JWT)

Frontend
  Vite + vanilla JS
  Bootstrap, Chart.js, Three.js

Edge
  Device Control API (FastAPI)
  ROS 2 Humble (Jetson Orin Nano)
  Mosquitto (MQTT)

Infra
  AWS EC2 (Ubuntu)
  Docker Compose
  nginx (리버스 프록시, SSL)
  MongoDB 6 (Replica Set rs0)
  MySQL 8.0
  Redis 7
  Pushgateway (선택)
```

## 배포 환경 (인수자가 자기 환경에 맞춰 설정)

| 항목 | 값 |
|---|---|
| EC2 IP / 호스트 | `<your-ec2-host>` |
| 도메인 | `<your-domain>` |
| Swagger | `https://<your-domain>/api/v1/docs` |

## 컨테이너 구성

```
nginx          → 80, 443
backend        → 8000 (내부)
mongodb        → 27017 (내부, Replica Set rs0)
mysql          → 127.0.0.1:3306
redis          → 6379 (내부)
mosquitto      → 1883 (TCP), 9001 (WebSocket)
device_control → 8001
pushgateway    → 9091 (On-Premise 장비 메트릭 수집용, 선택)
```

> Prometheus / Grafana 는 `docker-compose.yml` 에 주석 처리. 필요 시 활성화.

## 주요 경로 (EC2 호스트 가정)

```
환경변수:      /home/ubuntu/app/.env
nginx 설정:    /home/ubuntu/app/nginx/default.conf
MongoDB keyFile: /home/ubuntu/app/mongodb-keyfile
```

> 인수자가 다른 경로 사용 시 `docker-compose.yml` 의 bind mount 경로를 그에 맞게 조정.

## 환경변수 (.env) 주요 항목

```
# 공통
MYSQL_HOST=mysql
MYSQL_DATABASE=aura
MONGODB_HOST=mongodb
REDIS_HOST=redis
MQTT_BROKER_HOST=mosquitto

# Device Control API
MQTT_USERNAME=<broker-user>
MQTT_PASSWORD=<broker-password>
BACKEND_URL=http://backend:8000
JWT_SECRET=<your-jwt-secret>
SSS_BASE_URL=<sss-endpoint>          # 외부 enterprise SSS (없으면 SSS_DEMO_STUB=true 로 우회)
```

## DB 접속 정보 (개발 시)

```
MySQL (개발자 접속)
  접속: docker exec -it mysql mysql -u root -p$MYSQL_ROOT_PASSWORD aura
  SSH 터널 활용 시: SSH 22 → 내부 3306

MongoDB
  접속: docker exec -it mongodb mongosh -u admin -p$MONGO_INITDB_ROOT_PASSWORD \
         --authenticationDatabase admin
```

## 초기 데이터

```
site: site-001 (기본 데모 site)
admin: username=admin, password=<set-via-env-or-seed>
       password_hash 는 시드 스크립트에서 생성 (infra/mysql/init/02_data.sql 참조)
```
