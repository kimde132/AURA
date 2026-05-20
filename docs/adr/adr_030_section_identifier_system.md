# ADR-030: Section 식별자 체계 확정

## 날짜
2026-05-14

## 상태
확정

## 배경
ADR-028: section_id를 INT AUTO_INCREMENT으로 확정.
그러나 전수조사(2026-05-14) 결과 section_id 타입이 레이어마다 혼재하고 있음을 확인:
- MySQL sections.section_id → INT
- 백엔드 Python 모델 → str (일부), int (일부)
- MongoDB 저장 필드 → str
- AI 서버 → str 기반 구현
- 기업 문서 → string 타입으로 기술
- DCA → int 변환 시도 중이나 불완전

추가 문제: AI 서버가 영상 분석 결과에 section_id를 임베딩할 때 INT는 의미 파악이 어려움.

## 결정

### 식별자 4종 역할 분리

| 식별자 | 타입 | 예시 | 역할 |
|--------|------|------|------|
| `section_id` | INT AUTO_INCREMENT | 1, 2, 3 | DB PK. 외래키. 레이어 간 전달 기준 |
| `section_code` | VARCHAR(20) | S-1, S-2 | AI 서버 영상 임베딩. 사람 식별용 짧은 코드 |
| `section_name` | VARCHAR(100) | 의약품 A구역 1번 선반 | 화면 표시용 긴 이름 |
| `section_no` | INT | 1, 2, 3 | 임베디드 goto_sec.num. 플로터 이동 번호 |

### 레이어별 사용 식별자

| 레이어 | 사용 식별자 | 비고 |
|--------|-----------|------|
| DB / 백엔드 | `section_id` (INT) | 모든 연산, 외래키, API 내부 처리 |
| DCA | `section_id` (INT) | SSS /analyze/overview 호출 및 내부 처리 |
| AI 서버 | `section_code` (VARCHAR) | 영상 분석 결과 임베딩; settings-sync로 section_code → section_id 매핑 수신 |
| 임베디드 | `section_no` (INT) | MQTT goto_sec.num 전용 |
| 프론트엔드 | `section_name` + `section_code` | 표시 + 짧은 식별; API 요청 시 section_id |
| 기업 analysis | `section_id` (INT) | 기업 문서 string 기술은 오류 → 수정 요청 필요 |

### DDL 변경

```sql
ALTER TABLE sections
  ADD COLUMN section_code VARCHAR(20) NOT NULL UNIQUE
  AFTER section_name;

-- 기존 데이터 초기값 (calibration.json 기준 대문자)
UPDATE sections SET section_code = CONCAT('S-', section_id);
```

### settings-sync 응답 — section_mappings 추가

AI 서버 기동 시 수신하는 settings-sync 응답에 section_code → section_id 매핑 추가:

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

## 연동 흐름 (section 식별자 관점)

```
AI 서버
  영상에서 section_code("S-1") 감지
  → settings-sync 캐시에서 section_code → section_id(1) 변환
  → POST /scan-queue { sections: [1, 2, 3] }  ← section_id(INT)

DCA
  section_id(1) 기준으로 큐 관리
  → SSS POST /analyze/overview { section_id: 1 }  ← INT

SSS
  section_id: 1 기준으로 분석 → 응답 { section_id: 1 }

DCA
  SECTION_FINISH → 클라우드 POST /internal/scan/result { section_id: 1 }

백엔드
  section_id: 1 로 DB 조회/저장
```

## 이유
- AI 서버가 영상 분석 결과를 임베딩할 때 INT보다 짧은 코드(S-1)가 더 명확
- 타입 혼재로 인한 전수조사 CRITICAL C1/C5 해소
- 각 레이어가 자기 목적에 맞는 식별자만 사용하여 타입 불일치 방지

## 영향 범위
- `infra/mysql/init/01_ddl.sql`: section_code 컬럼 추가
- 전 레이어 section_id: int 통일 (C1/C5/W6 해소)
- MongoDB 저장 시 section_id int 캐스팅
- 백엔드 내부 API `/internal/ai/settings-sync` 응답에 section_mappings 추가
