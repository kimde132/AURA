# SSS API (외부 기업 분석 서버)

> 정본은 루트 [`docs/api/sss/external_api.md`](../../../../docs/api/sss/external_api.md)에 있다.
> 본 파일은 DCA 코드 옆에서 빠르게 참조하기 위한 포인터다 — 내용 갱신은 항상 루트 문서를 먼저 수정한 뒤 본 파일의 요약을 맞춘다.

## 빠른 참조

- **엔드포인트**: `POST /analyze/overview`, `POST /analyze/retry` (multipart/form-data)
- **Base URL**: `SSS_MODE` 환경변수
  - `local` (디폴트): `http://52.78.20.134:9000` (우리 GPU EC2)
  - `enterprise`: `http://paymentinapp.iptime.org:9000` (기업)
  - `SSS_BASE_URL` 직접 지정 시 우선 적용
- **타임아웃**: 60초
- **인증**: 없음 (내부망 가정)

## 호출 코드 위치
- 클라이언트: `app/real/analysis_server_real.py`
- 서비스: `app/services/motion_service.py:75-172`
- 응답 모델: `app/models/analysis.py`

## Request 핵심
- 모든 form 필드는 string으로 전송 (DCA가 `str()` 캐스팅)
- None 값인 선택 필드는 form에 포함하지 않음
- `image`: `("image.jpg", bytes, "image/jpeg")` multipart

## Response 핵심
- echo: 응답의 `scan_id`/`section_id`/`frame_id`는 요청 echo (SSS 자체 카운터 없음)
- `next_action` 분기: `SECTION_FINISH` / `RETRY` / `MOVE_FRONT|BACK` / `MOVE_LEFT|RIGHT|UP|DOWN` / `NEXT_AREA`
- v1/v2 응답 호환: `confirmed_items` 등이 있으면 v2로 분기

상세 필드표·샘플·정합성 메모는 [루트 문서](../../../../docs/api/sss/external_api.md)를 참조.
