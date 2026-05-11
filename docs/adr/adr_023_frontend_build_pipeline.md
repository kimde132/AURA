# ADR-023: Frontend 빌드 구조 Dockerfile 기반 전환

## 날짜
2026-05-11

## 상태
확정

## 배경
기존 Jenkins 빌드가 node:20-alpine 컨테이너를 직접 실행해
dist/를 호스트에 cp하는 방식이었음.
빌드 환경(Node 버전, 환경변수)이 Jenkinsfile에 하드코딩되어
유지보수가 어려웠음.

## 결정
- frontend/Dockerfile 신규 (multi-stage)
  Stage 1 (builder): node:20-alpine, npm ci, npm run build
  Stage 2 (runner): nginx:alpine, dist/ COPY
  VITE_* 환경변수: ARG로 빌드 시점 주입
- Jenkinsfile: docker run+cp → docker build + compose up 방식 전환
  빌드 인자(VITE_*) Jenkins에서만 제어
- docker-compose.yml: nginx 서비스가 image: aura-frontend 사용
  (서비스명 nginx 유지 — 리버스 프록시 역할 유지)
  정적 파일 volume mount 제거
  nginx conf / SSL 인증서 mount만 유지

## 이유
- Dockerfile로 빌드 환경을 코드로 관리
- 서비스명을 nginx로 유지한 이유:
  리버스 프록시(백엔드 API 프록시, SSL) 역할까지 담당하므로
  frontend로 교체 시 프록시 역할 단절 발생

## 영향 범위
- frontend/Dockerfile (신규)
- Jenkinsfile (Deploy Frontend stage)
- docker-compose.yml (nginx 서비스 image 변경)
