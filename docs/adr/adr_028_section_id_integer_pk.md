# ADR-028: Section ID 정수형 PK + section_name 분리

## 날짜
2026-05-14

## 상태
확정

## 배경
sections 테이블의 section_id를 'sec-A1', 'p1s1' 같은 의미있는 문자열로
설계하는 안이 검토됐으나, 여러 문제가 발견됨.
또한 SSS(Section Scan Server)와의 연동에서 section_id 타입이
integer여야 한다는 요구사항이 확인됨.

## 결정

### section_id: INT AUTO_INCREMENT PK
- 의미없는 자동 증가 정수 PK 사용
- 문자열 ID 방안 폐기

### 컬럼 분리
| 컬럼 | 타입 | 역할 |
|---|---|---|
| section_id | INT AUTO_INCREMENT PK | DB 식별자. SSS에 전달하는 integer |
| section_name | VARCHAR(100) | 표시용 레이블. 변경 가능 |
| section_no | INT | 임베디드 이동 번호. MQTT goto_sec.num에 사용 |

### 역할 구분
- section_id → SSS /analyze/overview 호출 시 전달 (integer, DB PK)
- section_no → MQTT `goto_sec { param: { type: "SECTION", num: "<section_no>" } }`
- section_name → 화면 표시, API 응답 denormalize용

## 이유

### 문자열 ID 폐기 이유
1. **확장성**: MVP 이후 플로터 재배치·섹션 재구성·다중 현장 확장 시
   문자열 ID 재발급 필요 → 외래키 연쇄 업데이트 발생
2. **SSS 타입 불일치**: Section Scan Server의 section_id 파라미터가
   integer 타입으로 지정됨. 문자열 전달 시 타입 변환 필요하거나 오류 발생
3. **의미 퇴색**: 의미있는 ID(sec-A1)는 시간이 지나 현장 구조가
   바뀌면 의미가 달라지거나 재사용 불가한 레거시로 남음

### section_name 분리 이유
- 표시용 이름은 운영 중 변경 가능해야 함 (예: 구역 이름 변경)
- ID와 분리해야 이름 변경 시 외래키 영향 없음

### section_no 분리 이유
- 임베디드(플로터 ROS 노드)는 섹션 번호를 정수 순번으로 관리
- DB PK(section_id)와 혼동 방지를 위해 별도 컬럼으로 분리

## 영향 범위
- infra/mysql/init/01_ddl.sql
  - sections.section_id: VARCHAR PK → INT AUTO_INCREMENT PK
  - capacity_settings.section_id: VARCHAR → INT NULL
  - camera_roi_mappings.section_id: VARCHAR → INT NULL
  - plotter_sections.section_id: VARCHAR → INT
- onpremise/embedded/device_control_api/app/models/section.py
  - SectionResponse.section_id: str → int
- onpremise/embedded/device_control_api/app/models/analysis.py
  - AnalysisResponse.section_id: str → int
- onpremise/embedded/device_control_api/app/services/motion_service.py
  - db_section_id: int, section_no_str: str 분리 관리
