# 01. 프로젝트 컨텍스트

## 프로젝트 개요
- **프로젝트명**: AURA (AI 비전 기반 지능형 재고 자율 운영 시스템)
- **도메인**: 병원 창고 의약품 재고 관리
- **목적**: AI 카메라로 재고 자동 스캔 → 실시간 재고 현황 제공
- **인계 대상**: DHL (오픈이노베이션 프로젝트)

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

Infra
  AWS EC2 (Ubuntu)
  Docker Compose
  Jenkins (CI/CD)
  nginx (리버스 프록시, SSL)
  MongoDB 6 (Replica Set rs0)
  MySQL 8
  Redis 7
  Mosquitto (MQTT)
  Prometheus + Grafana + Pushgateway
```

## EC2 인프라 현황
- **EC2 IP**: 43.203.121.15
- **도메인**: k14s302.p.ssafy.io
- **Jenkins**: k14s302.p.ssafy.io:8080
- **Swagger**: https://k14s302.p.ssafy.io/api/v1/docs

## 컨테이너 상태 (모두 정상)
```
nginx          → 80, 443
backend        → healthy (8000 내부)
mongodb        → healthy, PRIMARY (rs0)
mysql          → healthy (127.0.0.1:3306)
redis          → 6379 내부
mosquitto      → 1883, 9001
device_control → healthy (8001)
jenkins        → 8080
prometheus     → 9090 내부
grafana        → 3000 내부
pushgateway    → 9091
```

## 주요 경로
```
Jenkins workspace: /var/jenkins_home/workspace/S14P31S302/
  docker compose 실행 실제 경로:
  /var/lib/docker/volumes/app_jenkins_data/_data/workspace/S14P31S302/
환경변수: /home/ubuntu/app/.env
nginx 설정: /home/ubuntu/app/nginx/default.conf
MongoDB keyFile: /home/ubuntu/app/mongodb-keyfile
```

## 환경변수 (.env) 주요 항목
```
# 공통
MYSQL_HOST=mysql
MYSQL_DATABASE=aura
MONGODB_HOST=mongodb
REDIS_HOST=redis
MQTT_BROKER_HOST=mosquitto

# Device Control API 전용
MQTT_USERNAME=s302
MQTT_PASSWORD=1
# SSS_BASE_URL — ADR-039 enterprise (paymentinapp.iptime.org:9000) 기본값. override 필요할 때만 .env에 명시
BACKEND_URL=http://backend:8000  # ADR-047: section 좌표 등은 BE REST API로 조회
# ADR-047: MYSQL_*, REDIS_* 환경변수 제거됨 (DCA 직접 접근 폐기)
# 2026-05-20: DEVICE_MOCK_MODE / ANALYSIS_MOCK_MODE 변수 폐기 (real/mock 박멸, ADR-046 폐기)
```

## DB 접속 정보
```
MySQL (root — 백엔드/DBeaver)
  방법: DBeaver SSH 터널
  SSH: 43.203.121.15:22, ubuntu, Public Key
  DB: 127.0.0.1:3306, aura, root
  Driver: allowPublicKeyRetrieval=true, useSSL=false

MySQL (aura 유저 — Device Control API용, ADR-047 구현 후 불필요)
  user: aura, password: aura_pass, database: aura

MongoDB
  접속: docker exec -it mongodb mongosh -u admin -p {password} --authenticationDatabase admin
  비밀번호: .env의 MONGO_INITDB_ROOT_PASSWORD

MySQL 직접
  접속: docker exec -it mysql mysql -u root -p aura
  또는: docker exec -it mysql mysql -u aura -paura_pass aura
```

## 초기 데이터
```
site: site-001 (AURA 병원 창고)
admin: username=admin, password=Admin1234!
  password_hash: $2b$12$8Y6FlmX7x0ViMnlY.FnHJ..LgVEOTP3lX5D4uZVgvlQGcRly5zQGq
```

## GitLab 설정
```
브랜치 전략: develop/be (백엔드)
Merge method: Merge commit (변경됨, 이전: Fast-forward)
Squash: Allow (변경됨, 이전: Require)
```
