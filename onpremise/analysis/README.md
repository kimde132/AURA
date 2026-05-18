# SSS — GPU EC2 자체 분석 서버

> GPU EC2 자체 SSS 서버. 기업 SSS 불안정으로 실질 운영 서버로 사용.
> SSS_MODE=local 설정 시 이 서버(52.78.20.134:9000)로 연결.
> 목적/로직은 기업 SSS와 동일, URL만 다름.
> SSS_MODE=enterprise 로 언제든 기업 SSS로 전환 가능.

## 개요

- GPU EC2: 52.78.20.134 (ap-northeast-2, t3.medium)
- 포트: 9000
- 구현: pyzbar + OpenCV 기반 바코드 스캔
- 결정 근거: ADR-038 (GPU EC2 독립 배포), ADR-039 (SSS 이중화 전략)

## 설정

```env
SSS_BASE_URL=http://52.78.20.134:9000
ANALYSIS_MOCK_MODE=false
```

## 접속

```bash
ssh -i {key} ubuntu@52.78.20.134
cd ~/analysis
docker compose ps
```

## 배포

```bash
cd onpremise/analysis/
cp .env.example .env   # GPU EC2 IP 등 환경변수 설정
docker compose up -d --build
```

## 비고

- ADR-038: GPU EC2 독립 배포 결정 — enterprise SSS 연동 완료로 폐기
- ADR-039: SSS 이중화 전략 → enterprise 단일 운용으로 단순화
- enterprise 모드에서는 DCA `SSS_BASE_URL=http://paymentinapp.iptime.org:9000` 사용
- 기업 SSS 블로커 재발생 시 이 브랜치에서 GPU EC2 모드 복구 가능
