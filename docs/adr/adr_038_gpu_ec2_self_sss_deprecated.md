# ADR-038: GPU EC2 자체 분석 서버 (Deprecated, ADR-039로 대체)

## 날짜
2026-05-15 (최초) · 2026-05-15 (폐기 결정)

## 상태
**Deprecated** — ADR-039로 대체.
코드는 `feature/sss-self-impl` 브랜치에 보존, master에서는 삭제됨.

## 배경

기업 측 분석 서버(SSS, `paymentinapp.iptime.org:9000`)가 운영 시 다음 한계가 관찰됨:
- 외부 네트워크 의존성으로 응답 지연 변동 큼
- 일부 시점 무응답·타임아웃 발생
- 우리 측에서 분석 정확도를 직접 검증·튜닝 불가

이에 우리가 통제 가능한 자체 분석 서버를 GPU EC2에 독립 배포해 enterprise SSS의 대안으로 운영하는 방안을 결정했었다.

## (원) 결정

### 자체 SSS 배포 사양
- **EC2 인스턴스**: `52.78.20.134`, `t3.medium`, `ap-northeast-2` (서울 리전)
- **분석 스택**: `pyzbar` (바코드 디코딩) + OpenCV (이미지 전처리)
- **엔드포인트**: `http://52.78.20.134:9000/analyze/overview`, `/analyze/retry`
- DCA의 `SSS_MODE=local`로 본 서버 연결.

### 코드 위치
- `onpremise/analysis/` 디렉토리 (자체 SSS 구현)
- DCA `analysis_server_real.py`의 `_SSS_MODE_URLS["local"]` 매핑

## 폐기 사유

### GS1-128 판독 한계
- `pyzbar`는 일반 1D/2D 바코드 디코딩에는 충분하나, **약품 라벨의 GS1-128 형식**(AI(01) GTIN + AI(17) 유통기한 등)을 안정적으로 판독하지 못함.
- 동일 이미지를 기업 측 SSS가 정상 판독하는데 자체 SSS는 실패하는 케이스 다수.
- 약품 도메인 특화 OCR + 바코드 인식이 enterprise SSS의 핵심 가치임이 확인됨.

### 운영 비용 대비 이득 부재
- GPU EC2 운영 비용 ↑, 인식 정확도 ↓ — 명백한 trade-off.
- 분석 로직 자체 개발에 들이는 인적 리소스 대비 enterprise SSS 호출이 더 안정적·정확.

## 후속 처리

- **enterprise SSS 메인 채택** — ADR-039로 결정 (`paymentinapp.iptime.org:9000`).
- `SSS_MODE=local`은 호환을 위해 코드에 남기되 운영 트래픽 미사용.
- `onpremise/analysis/` 디렉토리는 master에서 삭제, `feature/sss-self-impl` 브랜치 보존 (이후 재검토 가능성 대비).
- DCA `analysis_server_real.py`의 mode 전환 로직 자체는 유지 (테스트 환경에서 `SSS_BASE_URL` 직접 지정 시 활용).

## 영향 범위 (폐기 처리)

- `onpremise/analysis/` 디렉토리 삭제 (master)
- `feature/sss-self-impl` 브랜치에 코드·README 보존
- ADR-039로 결정 위임 — 본 ADR은 이력 추적 목적으로만 보존
- `docs/api/sss/external_api.md` §1: enterprise·local 두 모드 명시하되 local은 GPU EC2(자체 SSS 삭제 상태)로 적힘

## 관계
- ADR-039 (SSS 연동 전략) → 본 ADR을 대체하는 최종 결정
- ADR-024 (분석 서버 응답 처리 파이프라인) → 분석 서버 선택과 무관하게 응답 처리 로직 유지
