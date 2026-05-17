# AURA 운영 런북

> 최종 업데이트: 2026-05-17
> EC2: Ubuntu 22.04 / 43.203.121.15 (k14s302.p.ssafy.io)
> 관리 방식: Docker Compose + Jenkins 자동 배포
> 퀵 레퍼런스 → `infrastructure_guide.md` | 초기 설치 → `EC2_server_setup_runbook_gitops.md`

---

## 1. 컨테이너 구성

| 컨테이너 | 이미지 | 포트 | 역할 |
|---|---|---|---|
| nginx | aura-frontend | 80, 443 | 리버스 프록시 + 프론트 서빙 |
| backend | app-backend | 8000 (내부) | FastAPI Backend API |
| device_control | app-device_control | 8001 | Device Control API (DCA) |
| mongodb | mongo:6 | 27017 (내부) | MongoDB Replica Set rs0 |
| mysql | mysql:8 | 127.0.0.1:3306 | MySQL DB |
| redis | redis:7-alpine | 6379 (내부) | JWT blacklist, 인원 캐시 |
| mosquitto | eclipse-mosquitto | 1883, 9001 | MQTT 브로커 |
| jenkins | jenkins/jenkins:lts | 8080 | CI/CD |
| prometheus | prom/prometheus | 9090 (내부) | 메트릭 수집 |
| grafana | grafana/grafana | 3000 (내부) | 메트릭 시각화 |
| pushgateway | prom/pushgateway | 9091 | On-Premise 메트릭 Push 수신 |

> 외부 노출 포트: **80, 443** (서비스), **8001** (DCA), **1883/9001** (MQTT), **8080** (Jenkins), **9091** (Pushgateway)

---

## 2. 배포 흐름

### 자동 배포 (Jenkins)
```
GitLab push → Jenkins 자동 트리거

backend/** 변경    → Deploy Backend stage 실행
frontend/** 변경   → Deploy Frontend stage 실행
infra/**,
docker-compose.yml → Reload Infra stage 실행
```

### 수동 빌드
```
Jenkins UI (EC2_IP:8080)
→ S14P31S302 파이프라인
→ Build Now
```

> 수동 빌드 시 Reload Infra stage도 실행됨 (triggeredBy UserIdCause)

---

## 3. 컨테이너 상태 확인

```bash
docker ps
```

### 정상 상태
```
mongodb   → (healthy)
mysql     → (healthy)
backend   → (healthy)
```

### MongoDB Replica Set 확인
```bash
docker exec -it mongodb mongosh -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin \
  --eval "rs.status().members[0].stateStr"
# PRIMARY 나오면 정상
```

---

## 4. 컨테이너 재시작

### 전체 재시작
```bash
sudo docker compose -f /home/ubuntu/docker-compose.yml up -d
```

### 특정 컨테이너만 재시작
```bash
docker restart {컨테이너명}
# 예: docker restart backend
```

### 컨테이너 교체 (설정 변경 시)
```bash
docker stop {컨테이너명}
docker rm {컨테이너명}
sudo docker compose -f /home/ubuntu/docker-compose.yml up -d {컨테이너명}
```

---

## 5. 로그 확인

```bash
# 최근 50줄
docker logs {컨테이너명} --tail 50

# 실시간 로그
docker logs {컨테이너명} -f

# 예시
docker logs backend --tail 50
docker logs mongodb --tail 30
```

---

## 6. DB 접속

### MySQL (터미널)
```bash
docker exec -it mysql mysql -u root -p
# 비밀번호: .env의 MYSQL_ROOT_PASSWORD

USE aura;
SHOW TABLES;
```

### MySQL (DBeaver SSH 터널)
```
SSH 탭
  Host/IP: 43.203.121.15
  Port: 22
  User Name: ubuntu
  Authentication Method: Public Key
  Private Key: K14S302T.pem 경로

Main 탭
  Server Host: 127.0.0.1
  Port: 3306
  Database: aura
  Username: {DB 유저명}
  Password: {DB 비밀번호}

Driver properties
  allowPublicKeyRetrieval: true
  useSSL: false
```

### MongoDB (터미널)
```bash
docker exec -it mongodb mongosh \
  -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin
```

---

## 7. 초기 데이터 재설정

> MySQL 볼륨 삭제 후 재생성 시 초기 데이터 자동 실행됨

```bash
docker stop mysql
docker rm mysql
docker volume rm app_mysql_data
sudo docker compose -f /home/ubuntu/docker-compose.yml up -d mysql
```

---

## 8. MongoDB Replica Set 수동 초기화

> MySQL 볼륨 재초기화(`docker volume rm app_mysql_data`) 후 Replica Set이 깨지는 경우 실행

```bash
docker exec -it mongodb mongosh \
  -u admin -p {MONGO_PASSWORD} \
  --authenticationDatabase admin \
  --eval "rs.initiate({_id:'rs0',members:[{_id:0,host:'mongodb:27017'}]})"
# "already initialized" 응답 → 이미 정상 상태 (오류 아님)
```

> ⚠️ MySQL 볼륨 재초기화 후에는 **반드시** 이 절차를 확인할 것.
> `rs.status().members[0].stateStr`가 "PRIMARY"이면 정상, 그렇지 않으면 위 명령 실행.

---

## 9. 설정 파일 위치

| 설정 | 경로 |
|---|---|
| 환경변수 | /home/ubuntu/app/.env |
| Nginx 설정 | /home/ubuntu/app/nginx/default.conf |
| Mosquitto 설정 | /home/ubuntu/app/mosquitto/mosquitto.conf |
| Prometheus 설정 | /home/ubuntu/app/prometheus/prometheus.yml |
| Grafana provisioning | /home/ubuntu/app/grafana/provisioning/ |
| MongoDB keyFile | /home/ubuntu/app/mongodb-keyfile |
| SSL 인증서 | /etc/letsencrypt/ |

---

## 10. MR 전 필수 작업 (Git)

```bash
git fetch origin
git rebase origin/master
git push origin {브랜치명} --force-with-lease
```

충돌 발생 시:
```bash
# 충돌 파일 수정 후
git add .
git rebase --continue
git push origin {브랜치명} --force-with-lease
```

---

## 11. 트러블슈팅

### MongoDB 재시작 루프
```bash
docker logs mongodb --tail 20
# keyFile 권한 문제 시
sudo chown 999:999 /home/ubuntu/app/mongodb-keyfile
chmod 400 /home/ubuntu/app/mongodb-keyfile
```

### Jenkins 빌드 후 컨테이너 이름 깨짐
```bash
# 이전 컨테이너 삭제
docker rm {이전_컨테이너_ID}
# 정상 이름으로 재시작
sudo docker compose -f ... up -d {컨테이너명}
```

### Prometheus 마운트 오류
```bash
# 설정 파일 수동 복사 (jenkins 컨테이너 내부 경로에서)
docker cp jenkins:/var/jenkins_home/workspace/S14P31S302/infra/prometheus/prometheus.yml \
   /home/ubuntu/app/prometheus/prometheus.yml
docker rm prometheus
sudo docker compose -f /home/ubuntu/docker-compose.yml up -d prometheus
```