# onpremise

온프레미스 배포 컴포넌트 모음.

## 구조

- `embedded/` — 플로터 제어, Jetson, Device Control API

## 추후 추가 예정

- `ai/` — 모션 추론 서버 (AI팀 협의 후 이동 예정)

## 배포 환경

- **개발**: EC2에 임시 배포 (`docker-compose.yml` 의 `device_control` 서비스)
- **운영**: 온프레미스 노트북에서 직접 실행 (Get Started 문서 예정)
