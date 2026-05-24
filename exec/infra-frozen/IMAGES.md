# Docker 이미지 — Freeze 시점 (2026-05-22)

`demo-frozen-2026-05-22` 시점에 운영 EC2에서 사용 중이던 이미지 메타정보.

## 1. 출처 정책

- 운영자가 운영 EC2에서 `docker save` 로 각 이미지를 tar로 export → **S3 버킷에 그대로 업로드** 보관
- 본 디렉토리에는 이미지 바이너리를 두지 않음 (저장소 비대화 방지). S3 경로만 기록.

## 2. 이미지 목록

| 서비스 | 이미지 (compose 기준) | tar 파일명 (권장) | S3 경로 | image digest (sha256) |
|---|---|---|---|---|
| nginx       | `aura-frontend` (local build, latest)              | `aura-frontend.tar`         | `s3://<TODO>/<TODO>/aura-frontend.tar`         | `sha256:<TODO>` |
| backend     | local build from `./backend`                       | `aura-backend.tar`          | `s3://<TODO>/<TODO>/aura-backend.tar`          | `sha256:<TODO>` |
| mongodb     | `mongo:6`                                          | `mongo-6.tar`               | `s3://<TODO>/<TODO>/mongo-6.tar`               | `sha256:<TODO>` |
| mysql       | `mysql:8`                                          | `mysql-8.tar`               | `s3://<TODO>/<TODO>/mysql-8.tar`               | `sha256:<TODO>` |
| redis       | (compose 참고 — 통상 `redis:7`)                     | `redis-7.tar`               | `s3://<TODO>/<TODO>/redis-7.tar`               | `sha256:<TODO>` |
| mosquitto   | (compose 참고 — 통상 `eclipse-mosquitto:latest`)    | `mosquitto.tar`             | `s3://<TODO>/<TODO>/mosquitto.tar`             | `sha256:<TODO>` |
| device_control_api (DCA) | local build                          | `aura-dca.tar`              | `s3://<TODO>/<TODO>/aura-dca.tar`              | `sha256:<TODO>` |
| jenkins     | `jenkins/jenkins:lts`                              | `jenkins-lts.tar`           | `s3://<TODO>/<TODO>/jenkins-lts.tar`           | `sha256:<TODO>` |
| pushgateway | `prom/pushgateway:latest`                          | `pushgateway.tar`           | `s3://<TODO>/<TODO>/pushgateway.tar`           | `sha256:<TODO>` |

> **TODO**: 운영자(또는 강동휘 본인)가 S3 버킷명·prefix·각 이미지의 digest를 채워 넣을 것.
> digest는 `docker inspect <image> --format '{{.Id}}'` 또는 `docker images --digests` 로 확인.

## 3. 이미지 export·import 명령

### 3-1. Export (운영 EC2에서, freeze 시점에 이미 완료된 작업)

```bash
docker save aura-frontend                    | gzip > aura-frontend.tar.gz
docker save aura-backend                     | gzip > aura-backend.tar.gz
docker save mongo:6                          | gzip > mongo-6.tar.gz
docker save mysql:8                          | gzip > mysql-8.tar.gz
docker save eclipse-mosquitto                | gzip > mosquitto.tar.gz   # 정확한 image name은 compose 확인
docker save redis:7                          | gzip > redis-7.tar.gz     # 동일
docker save aura-dca                         | gzip > aura-dca.tar.gz
docker save jenkins/jenkins:lts              | gzip > jenkins-lts.tar.gz
docker save prom/pushgateway:latest          | gzip > pushgateway.tar.gz

# 업로드 (예시)
aws s3 cp aura-frontend.tar.gz s3://<bucket>/<prefix>/
# ... 동일 패턴
```

### 3-2. Import (재배포 환경에서)

```bash
# S3에서 받아오기
aws s3 cp s3://<bucket>/<prefix>/aura-frontend.tar.gz ./
# ...

# 로드
gunzip -c aura-frontend.tar.gz | docker load
gunzip -c aura-backend.tar.gz  | docker load
# ... 동일 패턴

# digest 검증
docker images --digests | grep -E "aura-frontend|mongo|mysql|..."
# IMAGES.md §2 의 "image digest" 컬럼과 일치 확인
```

## 4. compose 사용 시 주의

`exec/infra-frozen/docker-compose.frozen.yml` 의 image 라인은 freeze 시점 tag(`mongo:6`, `mysql:8` 등) 그대로다.
**docker hub의 동일 tag가 시간이 지나면 minor/patch update**되어 freeze 시점과 달라질 수 있으므로,
재배포 시에는 본 IMAGES.md의 **image digest로 정확히 매칭**되는 tar를 load한 뒤 compose up 할 것.

엄격하게 가려면 compose의 `image: mongo:6` 를 `image: mongo@sha256:<digest>` 형태로 변경하여 사용 가능.

## 5. 검증

재배포 후 다음 검증 통과해야 freeze 본과 동일한 상태로 간주:

- [ ] 모든 컨테이너 `docker compose ps` 상 healthy / running
- [ ] `exec/db_dumps/CHECKSUMS.sha256` 의 dump 파일 검증 OK
- [ ] `exec/demo_scenario.md` §2 (시연 흐름 9 step) 모두 통과
- [ ] 알림 자동 발생 + auto-close 동작 확인
