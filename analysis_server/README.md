# Analysis Server (구현 영역)

> 시스템 다이어그램에서 **SSS (Section Scan Server)** 로 부르는 외부 분석 서버. 인수자가 직접 구현해야 하는 영역입니다.

이 디렉토리는 **인수자가 직접 구현하는 분석 서버**의 자리표시자입니다. AURA 본 저장소에는 분석 서버 코드가 포함되어 있지 않으며, 운영 시에는 외부 GPU 서버에 별도 배포된 서버를 호출하는 구조입니다.

## 역할

- DCA(장비 제어 서버)로부터 카메라 촬영 이미지를 받아 분석
- 재고 변화 / OCR / barcode / depth 결과를 산출
- DCA에 `next_action` (overview / retry / done)을 회신해 motion 루프 제어

```
DCA  ── POST /analyze/overview ─▶ Analysis Server (SSS)
DCA  ── POST /analyze/retry    ─▶ Analysis Server (SSS)
DCA  ◀── next_action JSON      ── Analysis Server (SSS)
```

## 인터페이스 명세

**정본**: [`../docs/api/sss/external_api.md`](../docs/api/sss/external_api.md)

문서 내용:
- 두 엔드포인트의 Request (multipart/form-data) / Response (JSON) 스키마
- `AnalysisResponse` pydantic 모델 (참고용)
- next_action 분기 정책 (overview · retry · done)
- DCA 호출자 코드 위치 및 timeout / 인증 정책

## 구현 시 권장 사항

1. **언어/프레임워크**: 자유. 기존 호출 측은 Python FastAPI 기반이지만, 분석 서버 자체는 어떤 언어로든 가능 (multipart HTTP 서버이면 됨).
2. **인증**: 인터페이스 명세상 인증 없음 (내부망 가정). 인터넷 노출 시 IP 화이트리스트 또는 별도 인증 레이어를 권장.
3. **타임아웃**: DCA는 60초 타임아웃으로 호출. 분석이 더 오래 걸리면 비동기 queue + 폴링 구조로 변경 협의 필요.
4. **GPU 요구사항**: 기존 운영 환경은 별도 GPU 서버. CPU 추론은 가능하지만 latency 영향 큼.
5. **선택 필드 처리**: 요청에 `x_mm`, `y_mm`, `z_mm`, `camera_id`, `calibration_id`는 누락될 수 있음 (선택 필드 생략 규칙).

## 검증

DCA 측 호출 흐름은 다음에서 확인:
- `edge/device_control_api/app/real/analysis_server_real.py`
- `edge/device_control_api/app/services/motion_service.py`

테스트용 mock 서버는 `edge/device_control_api/app/mock/` 안에 있으니, 인터페이스 동작 확인용으로 참고 가능.

## 용어 참고

- 코드/디렉토리: `analysis_server`, `AnalysisServerReal`, `analysis_server_real.py`
- 시스템 다이어그램 · API 명세: **SSS** (Section Scan Server)
- 두 표현은 같은 서버를 지칭합니다.