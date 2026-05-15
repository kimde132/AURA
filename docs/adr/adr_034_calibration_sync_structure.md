# ADR-034: calibration 연동 구조 확정 (B안)

## 날짜
2026-05-14

## 상태
확정

## 배경

### A안 (폐기)
camera_roi_mappings 테이블에 `pixel_x1/y1/x2/y2` 컬럼을 추가하고,
AI 서버가 settings-sync 응답으로 해당 픽셀 좌표를 pull하는 구조.

A안의 문제:
- 카메라 캘리브레이션은 AI 서버가 직접 측정하는 값
- SSAFY 백엔드가 픽셀 좌표를 사전 관리하는 구조는 역방향 (AI팀이 먼저 측정 → 우리가 입력)
- 실제 운영 시 캘리브레이션 재수행마다 DB 수동 업데이트 필요 → 운영 비효율

## 결정 (B안 채택)

### 방향 전환: pull → push
AI 서버가 calibration.json을 settings-sync 요청 body에 포함하여 **PUSH**.
SSAFY 백엔드는 수신 후 MongoDB `calibrations` 컬렉션에 upsert.
`camera_roi_mappings`의 pixel 컬럼은 추가하지 않음 (A안 폐기).

### AI 서버 calibration.json 기반 plotter_id 자체 결정
AI 서버가 calibration.json의 plotter 폴리곤 영역 기준으로 plotter_id를 자체 결정:
- 사람 Bounding Box 중심점이 특정 plotter 폴리곤 내에 포함될 때 해당 plotter_id 사용
- 매칭 없는 경우 → 이벤트 미발송 (단순 통행으로 처리)

### MongoDB calibrations 컬렉션 스키마

```json
{
  "site_id": "site-001",
  "camera_id": "camera-001",
  "plotters": [
    { "id": "plotter-001", "type": "plotter", "points": [[129,82],[425,88],[406,476],[113,476]] }
  ],
  "sections": [
    { "id": "S-1", "type": "section", "plotter_id": "plotter-001", "points": [...] }
  ],
  "camera_resolution": { "width": 640, "height": 480 },
  "updated_at": "2026-05-14T00:00:00Z"
}
```
UNIQUE 인덱스: (site_id, camera_id)

### POST /internal/ai/settings-sync 요청 스키마

```json
{
  "site_id": "site-001",
  "camera_id": "camera-001",
  "calibration": {
    "plotters": [
      { "id": "plotter-001", "type": "plotter", "points": [[129,82],[425,88],[406,476],[113,476]] }
    ],
    "sections": [
      { "id": "S-1", "type": "section", "plotter_id": "plotter-001", "points": [[193,152],[251,158],[246,239],[193,228]] }
    ],
    "camera_resolution": { "width": 640, "height": 480 }
  }
}
```

### POST /internal/ai/settings-sync 응답 스키마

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

### 호출 시점
1. AI 서버 기동 시 (항상)
2. calibration.json 변경 시

## ADR-027 변경 사항
- settings-sync: pull → push 방향 전환
- `plotter_pixel_mappings` 응답 제거 (AI 서버가 calibration.json에서 자체 결정)
- `camera_roi_mappings` pixel 컬럼 폐기 (A안 전면 철회)

## 이유
- AI 서버가 측정한 캘리브레이션을 AI 서버가 관리하는 것이 역할 분리 원칙에 부합
- SSAFY가 픽셀 좌표를 관리하면 캘리브레이션 변경 시 운영 비효율 발생
- Push 구조로 AI 서버 기동 시 자동으로 최신 calibration 동기화

## 영향 범위
- 클라우드 백엔드 `api/v1/internal.py`: POST /internal/ai/settings-sync 구현
- MongoDB: `calibrations` 컬렉션 신규
- `infra/mysql/init/01_ddl.sql`: `camera_roi_mappings` pixel 컬럼 미추가 (A안 폐기)
- AI 서버: settings-sync 요청 시 calibration.json body 포함, section_mappings 캐시
