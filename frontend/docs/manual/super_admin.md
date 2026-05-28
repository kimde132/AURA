# Super Admin 사용 매뉴얼

> 대상: **시스템 관리자** (super_admin 역할)
> 함께 보기: [전체 매뉴얼 인덱스](README.md)

Super Admin 은 AURA 의 최상위 권한 계정으로, 회사·사이트·운영자 계정 발급을 담당합니다. 일상 운영 화면(대시보드·재고·알림)은 노출되지 않으며, **사용자 관리 + 회사 관리** 두 화면에 집중되어 있습니다.

---

## 1. 로그인

1. 브라우저로 AURA 접속
2. 사용자명 / 비밀번호 입력 후 **"로그인"** 클릭

### Mock 모드 테스트 계정

| 사용자명 | 비밀번호 |
|---|---|
| `admin` | `Admin1234!` |

> 실 BE 모드에서는 사내 시스템 관리자가 별도 발급한 계정을 사용합니다.

---

## 2. 화면 구성

Super Admin 은 운영 현장 메뉴 대신 시스템 관리 전용 메뉴 2개가 노출됩니다.

| 메뉴 | 위치 | 설명 |
|---|---|---|
| 사용자 관리 | 사이드바 1번 | 모든 site 의 사용자 전체 관리 |
| 회사 관리 | 사이드바 2번 | Customer / Region / Site 계층 관리 |

> 그 외 **플로터 시뮬레이터** (`/sim`) 가 사이드바에 노출됩니다 — super_admin 본 책임은 아니지만 시연·디버그용으로 필요상 추가. 자세한 시나리오는 [`presentation/scenarios/plotter_sim.md`](../presentation/scenarios/plotter_sim.md).

> Super Admin 은 site/zone scope 제한이 없습니다. 모든 customer · region · site · zone 의 데이터를 볼 수 있습니다.

---

## 3. 사용자 관리 (`/users`)

운영자(ops_manager) 의 사용자 관리 화면과 동일하지만, Super Admin 은 모든 site 의 사용자를 한 표에서 볼 수 있고 site 간 권한 이동도 가능합니다.

### 사용자 목록

- 모든 사용자 (모든 site) 가 표시됩니다.
- 필터: 역할 (field_manager / ops_manager / super_admin / ai_monitor) / site
- 검색: 사용자명 / 이메일

### 신규 사용자 추가

1. 우상단 **"+ 사용자 추가"** 클릭
2. 모달에서 입력:
   - 사용자명 / 이메일
   - 역할 (4종 중 선택)
   - 소속 site
   - 권한 zone (field_manager 의 경우 필수)
3. **"등록"** → 임시 비밀번호 모달 자동 노출 → Copy 후 사용자에게 전달

### 운영자(ops_manager) 발급

- 신규 site 의 ops_manager 를 발급할 때 가장 빈번히 사용
- 발급 후 ops_manager 가 본인 site 의 field_manager·ai_monitor 를 직접 발급하도록 권한이 자동 위임됩니다

### 비밀번호 재발급 / 권한 편집

- 운영자 매뉴얼과 동일 흐름 ([ops_manager.md §9](ops_manager.md#9-사용자-관리-users--운영자-전용) 참조)

---

## 4. 회사 관리 (`/companies`)

Customer · Region · Site 계층을 관리합니다. 새 고객사를 추가하거나 site 를 추가할 때 사용합니다.

### 계층 구조

```
Customer (고객사)
  └─ Region (지역)
       └─ Site (창고/지점)
            └─ Zone (운영 단위, 사용자 권한 매핑 대상)
```

### 화면 구성

- 좌측: Customer 트리 (각 Customer 아래에 Region/Site 펼쳐 보기)
- 우측: 선택한 항목의 상세 정보 + 편집 폼

### 신규 등록

#### Customer 추가

1. 좌측 트리 상단 **"+ 고객사"** 클릭
2. 모달에서 customer 명 + 산업군 + 담당자 이메일 입력
3. **"등록"** 클릭

#### Region 추가

1. Customer 트리에서 대상 Customer 클릭
2. Customer 우측 패널의 **"+ 지역 추가"** 클릭
3. 지역명 + 국가 코드 입력 후 등록

#### Site 추가

1. Region 클릭 후 **"+ 사이트 추가"** 클릭
2. site_id (영문/숫자, 시스템 전역 고유) + 사이트명 + 주소 입력
3. 등록 후 해당 site 에 운영자 발급 가능

### 편집 / 삭제

- 항목 우측의 **편집(연필)** 아이콘 → 인라인 편집
- 삭제는 하위 항목이 없을 때만 가능 (안전장치)

> 시연/개발 환경에서는 회사 관리 기능이 일부 mock 모드로 동작할 수 있습니다 (`*_BACKEND_READY=false` 가드).

---

## 5. 내 계정 / 언어 / 로그아웃

- 사용법은 [현장 매니저 매뉴얼 §8~10](field_manager.md#8-내-계정--비밀번호-변경) 과 동일

---

## 자주 묻는 동작

| 상황 | 동작 |
|---|---|
| 메뉴가 사용자/회사 둘 뿐 | 정상. Super Admin 은 운영 화면 미노출 |
| 회사 등록 후 다른 운영자 화면에 안 보임 | 운영자가 본인 site 에만 접근 가능. site 매핑 확인 |
| 사용자 추가 시 site 선택 필수 | super_admin / ai_monitor 는 site 무관, field_manager / ops_manager 는 site 필수 |
| 임시 비밀번호 보안 우려 | 1회성 모달 표시 + 사용자 첫 로그인 후 비밀번호 변경 권장 |
