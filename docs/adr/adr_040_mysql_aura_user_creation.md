# ADR-040: MySQL `aura` 유저 생성 — init SQL + Jenkins 이중 방어

## 날짜
2026-05-16

## 상태
확정 (단, ADR-047 적용 후 DCA의 aura 유저 사용 시점은 감소)

## 배경

DCA(이전 구조) 및 일부 운영 도구가 MySQL `aura` 유저로 DB에 접근해야 했다. 유저 생성 방식으로 `docker-compose.yml`의 `MYSQL_USER` / `MYSQL_PASSWORD` 환경변수를 사용했으나 다음 한계가 드러남:

- **`MYSQL_USER` 환경변수는 볼륨 *초기화* 시에만 적용**됨. 즉 기존 MySQL 데이터 볼륨이 살아 있는 상태에서 환경변수만 바꿔도 새 유저가 생성되지 않음.
- 운영 EC2에서 MySQL 볼륨은 보존되므로(데이터 손실 방지), 환경변수 의존만으로는 유저 생성 보장 불가.
- Jenkins 빌드가 매번 신뢰할 수 있는 상태로 유저를 확보하지 못함 → 배포 후 DCA가 권한 오류로 기동 실패 가능.

## 결정

### 이중 방어 — init SQL + Jenkins Setup MySQL User 스테이지

#### (1) `infra/mysql/init/00_user.sql`
- MySQL 컨테이너의 init 스크립트 디렉토리(`/docker-entrypoint-initdb.d/`)에 배치.
- **신규 배포(볼륨 초기화)** 시 자동 실행되어 `aura` 유저 + 권한 생성.
- 효과: 깨끗한 환경에 배포할 때 환경변수만으로 부족한 부분을 SQL로 명시.

#### (2) Jenkinsfile `Setup MySQL User` 스테이지
- 매 배포 시 `docker exec mysql mysql -uroot ...`로 멱등 실행:
  ```sql
  CREATE USER IF NOT EXISTS 'aura'@'%' IDENTIFIED BY 'aura_pass';
  GRANT ALL PRIVILEGES ON aura.* TO 'aura'@'%';
  FLUSH PRIVILEGES;
  ```
- **기존 배포(볼륨 보존)** 환경에서도 매 빌드마다 멱등 실행되어 유저·권한 정렬.
- 효과: init SQL이 안 도는 케이스를 Jenkins가 메꿔줌.

## 이유

- **`MYSQL_USER` 환경변수의 한계 보완**: docker-entrypoint 동작 방식이 의도와 어긋남.
- **신규/기존 양쪽 안정성**: init SQL(신규 자동) + Jenkins(기존 멱등) — 두 경로가 서로 보완.
- **`CREATE USER IF NOT EXISTS`로 멱등성 확보**: Jenkins가 매 빌드마다 실행해도 부작용 없음.
- **운영 사고 예방**: 볼륨 보존 정책과 유저 생성 정책이 충돌하지 않도록 보장.

## 영향 범위

- `infra/mysql/init/00_user.sql` (신규)
- `Jenkinsfile` — `Setup MySQL User` 스테이지 추가
- `docker-compose.yml` — `MYSQL_USER`/`MYSQL_PASSWORD` 환경변수는 유지하되 안정성 확보 책임은 SQL/Jenkins로 이전
- `docs/project/01_project_context.md` — DB 접속 정보 섹션에 `aura` 유저 명시 (ADR-047 적용 후 사용 감소 명시)

## 후속 영향 — ADR-047 적용 후

ADR-047(DCA DB 의존성 제거)로 DCA가 MySQL 직접 접근을 폐기했기 때문에, `aura` 유저의 활용 시점은 현재 다음으로 축소:
- 운영자 디버깅 (`docker exec mysql mysql -uaura -paura_pass aura`)
- 일부 외부 운영 도구

본 ADR의 이중 방어 구조 자체는 여전히 유효하며, 향후 다른 서비스가 `aura` 유저를 사용해야 할 경우에도 안전성 보장.

## 관계
- ADR-047 (DCA DB 의존성 제거) → `aura` 유저의 주 사용처가 사라졌으나 본 ADR 자체는 보존
- 배포 인프라 (Jenkinsfile) — 본 ADR 따른 스테이지 유지
