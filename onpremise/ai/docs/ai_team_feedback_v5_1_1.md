# AI 서버 API 명세 v5.1 검토 결과 + 연동 확정

> 작성: SSAFY 백엔드팀
> 대상: AI 서버팀

---

## 1. v5.1 수용 항목 ✅

| 항목 | v5 | v5.1 (반영) |
|------|-----|------------|
| ZONE_EXIT → PLOTTER_EXIT | ZONE_EXIT | PLOTTER_EXIT |
| plotter_id nullable | null 가능 | null 불가 (필수) |
| 출입 이력 기준 | 무조건 기록 | PLOTTER_ENTER 후 PLOTTER_EXIT만 유효 집계 |
| 단순 통행 무시 | 명시 없음 | plotter 영역 밖 감지 시 이벤트 미발송 |
| PLOTTER_EXIT 처리 | 즉시 재개 | current_person_count == 0 확인 후 재개 |

---

## 2. plotter_id 결정 방식

기존 ROI 접근 기준(체류시간 2초 이상 or 모션 감지) 그대로 사용하시면 됩니다.
calibration.json의 plotter 폴리곤 영역 기준으로 판별하는 방식도 그대로 유지하시면 됩니다.

저희가 보낸 PLOTTER_REGIONS 예시는 개념 설명용이었습니다. 무시하셔도 됩니다.

---

## 3. calibration.json 연동 방식 확정

calibration.json을 settings-sync 호출 시 함께 전송해주시면
저희가 파싱해서 DB에 저장합니다.
AI 서버는 calibration.json 하나만 관리하시면 됩니다.

### settings-sync 요청 변경

```
POST /api/v1/internal/ai/settings-sync

기존: { site_id }
변경: { site_id, camera_id, calibration: { ...calibration.json 내용 } }
```

요청 예시:
```json
{
  "site_id": "site-001",
  "camera_id": "fixed-camera-01",
  "calibration": {
    "plotters": [
      {
        "id": "plotter-001",
        "type": "plotter",
        "points": [[129,82],[425,88],[406,476],[113,476]]
      }
    ],
    "sections": [
      {
        "id": "S-1",
        "type": "section",
        "plotter_id": "plotter-001",
        "points": [[193,152],[251,158],[246,239],[193,228]]
      }
    ]
  }
}
```

### settings-sync 응답

```json
{
  "timezone": "Asia/Seoul",
  "delay_sec": 5,
  "section_mappings": [
    { "section_code": "S-1", "section_id": 1, "section_no": 1 },
    { "section_code": "S-2", "section_id": 2, "section_no": 2 }
  ]
}
```

section_mappings는 section_code("S-1") → section_id(int) 변환용입니다.
/scan-queue 호출 시 sections: [1, 2, 3] (int)로 전달하실 때 필요합니다.

---

## 4. /event/access 확정 스펙

### PLOTTER_ENTER
```json
{
  "event_type": "PLOTTER_ENTER",
  "camera_id": "fixed-camera-01",
  "plotter_id": "plotter-001",
  "current_person_count": 1,
  "timestamp": "2026-05-14T06:30:00Z"
}
```

### PLOTTER_EXIT
```json
{
  "event_type": "PLOTTER_EXIT",
  "camera_id": "fixed-camera-01",
  "plotter_id": "plotter-001",
  "current_person_count": 0,
  "timestamp": "2026-05-14T06:30:05Z"
}
```

---

## 5. /set-position → /scan-queue 변경

AI 서버가 호출하는 탐색 목록 전달 엔드포인트 경로가 변경됩니다.

```
기존: POST /set-position
변경: POST /scan-queue
```

요청/응답 스키마는 동일합니다.

```json
{
  "sections": [1, 2, 3],
  "plotter_id": "plotter-001"
}
```

sections는 section_mappings에서 조회한 section_id(int)로 전달해주세요.

---

## 6. 미확정 항목 (확인 요청)

| 항목 | 내용 |
|------|------|
| plotter_id 명명 규칙 | calibration.json 기준 "plotter-001" 형식으로 확정인가요? |
| camera_id 명명 규칙 | "fixed-camera-01" 형식 확정 필요 |
| settings-sync 주기 | 기동 시 1회 + 변경 시 재전송으로 충분한가요? |
