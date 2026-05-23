# Infra Frozen Snapshot — 2026-05-22

`demo-frozen-2026-05-22` tag 시점의 인프라 구성을 영구 보존한다.

목적: 시연 환경을 **언제든 동일하게 재현**하기 위한 인프라 사본.

## 파일

| 파일 | 설명 |
|---|---|
| `docker-compose.frozen.yml` | 프로젝트 루트 `docker-compose.yml`의 5/22 시점 사본 |
| `IMAGES.md` | 각 서비스가 사용한 이미지 메타정보 + S3 백업 위치 |
| `README.md` | (이 파일) |

## 동결 SHA

- git tag: `demo-frozen-2026-05-22`
- master commit: `e1ed275`
- release branch: `release/demo-2026-05-22`

## 재배포 시퀀스 (개념)

1. `git checkout demo-frozen-2026-05-22` 또는 `git checkout release/demo-2026-05-22`
2. `exec/infra-frozen/docker-compose.frozen.yml`을 base로 호스트에 배치 (또는 루트 compose와 비교 후 차이 확인)
3. `exec/infra-frozen/IMAGES.md`의 S3 경로에서 freeze 시점 이미지 tar 받기 → `docker load`
4. `exec/db_dumps/CHECKSUMS.sha256`으로 dump 무결성 검증 → `exec/db_dumps/README.md §3` 절차대로 복원
5. `docker compose up -d` → 정상 기동 확인 (`docker compose ps`)

## 이 디렉토리가 다루지 않는 것

- 호스트의 `/home/ubuntu/app/.env` (비밀값) — 별도 안전 채널로 전달
- `/etc/letsencrypt/` (SSL 인증서) — 호스트별 갱신
- `/home/ubuntu/app/nginx/conf.d/` (nginx 설정 사본) — `infra/nginx/`에서 derive 또는 호스트 보관본

## 갱신 정책

- 본 디렉토리의 파일은 **freeze tag 시점 그대로** 둘 것
- 새 freeze가 필요한 경우 새 디렉토리(예: `infra-frozen-2026-XX-YY/`)를 추가, 기존은 보존
