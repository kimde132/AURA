# ADR-031: /set-position 엔드포인트 분리 (/scan-queue 신설)

## 날짜
2026-05-14

## 상태
확정. ADR-039에 의해 /scan-queue는 goto_sec 이동 후 SSS 역호출 대기로만 동작 (DCA 자체 스캔 루프 없음).

## 배경
/set-position 엔드포인트를 AI 서버와 기업 analysis server가 모두 호출하는 상황.
두 호출 주체의 목적이 달라 스키마 3자 충돌 발생:
- AI 서버: 탐색할 section 목록 전달 `{ sections: int[], plotter_id }`
- 기업 analysis server: 단일 section 시작점 이동 `{ position_type, section_id, section_no }`
- DCA 현재 구현: `position: str` ("HOME"|"SECTION:N") 단일 문자열

## 결정

### 엔드포인트 분리

| 엔드포인트 | 호출 주체 | 목적 |
|-----------|---------|------|
| POST /scan-queue | AI 서버 전용 | 탐색할 section 목록 전달 |
| POST /set-position | 기업 analysis server 전용 | 단일 위치 이동 |

### /scan-queue 스키마 (AI 서버 → DCA)

```json
{
  "sections": [1, 2, 3],
  "plotter_id": "plotter-001"
}
```
- sections: int[] (section_id 목록, ADR-030 기준)

### /set-position 스키마 (기업 analysis server → DCA)

```json
{
  "position_type": "SECTION",
  "section_id": 1,
  "section_no": 1
}
```
- position_type: HOME | SECTION | CUSTOM
- section_id: int (ADR-030 기준)
- section_no: int (goto_sec.num 기준)
- 기업 문서(08_enterprise_spec) 준수

## 이유
- 스키마가 다른 두 호출 주체를 단일 엔드포인트로 처리하면 라우팅·검증 복잡도 증가
- 엔드포인트 분리로 각 호출 주체의 의도가 명확해짐
- AI 서버와 기업 서버가 독립적으로 스펙 변경 가능

## 영향 범위
- DCA `api/v1/scan_queue.py`: 신규 (POST /scan-queue)
- DCA `api/v1/plotter.py`: /set-position 스키마 변경 (position_type, section_id: int, section_no)
- AI 서버: /set-position → /scan-queue 호출 경로 변경 (AI팀 통보 필요)
- 기업 analysis server: /set-position 스키마 변경 통보 필요
- `docs/api/ai_api_spec.md`: /set-position → /scan-queue 반영
