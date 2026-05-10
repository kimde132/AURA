# 팀원 온보딩 가이드 — Claude & Jira 활용

> AURA 프로젝트 (S14P31S302)
> Jira를 직접 관리하기 번거롭다면 Claude에게 맡기세요.

---

## 1. Claude로 Jira 쓰는 법 (가장 빠른 방법)

### 방법 A — claude.ai에서 직접 요청

[claude.ai](https://claude.ai) 에 접속 후 채팅으로 요청하면 됩니다.

**Jira MCP 연결 (최초 1회)**

1. claude.ai 접속
2. 채팅창 왼쪽 아래 **플러그 아이콘(🔌)** 또는 **Tools** 메뉴 클릭
3. **Atlassian Rovo** 검색 후 **Connect** 클릭
4. Atlassian(ssafy.atlassian.net) 계정으로 로그인
5. 완료 — 이후 Claude가 Jira를 직접 읽고 씁니다

**연결 후 이렇게 요청하세요**

```
# 이슈 생성
"S14P31S302 프로젝트에 [BE] 재고 부족 알림 API 구현 작업 이슈 만들어줘"

# 내 이슈 조회
"S14P31S302에서 내 담당 이슈 목록 보여줘"

# 이슈 상태 변경
"S14P31S302-439 이슈 완료로 바꿔줘"

# 스프린트 현황
"S14P31S302 프로젝트 현재 진행 중인 이슈 목록 보여줘"
```

---

## 2. Git 작업 흐름 (컨벤션 요약)

### 작업 시작할 때

```bash
# 1. Jira에서 이슈 확인 (또는 Claude에게 이슈 번호 물어보기)
# 2. 브랜치 생성
git switch master
git pull origin master
git switch -c feature/{파트}/{이슈번호}-{작업내용}

# 예시
git switch -c feature/be/S14P31S302-439-MongoDB-인덱스-생성
git switch -c feature/fe/S14P31S302-430-README-작성
git switch -c feature/ai/S14P31S302-418-Depth-수량-계산-검증
```

### 커밋할 때

```bash
# 형식: {type}: {내용} [{이슈번호}]
git commit -m "feat: 로그인 API 구현 [S14P31S302-42]"
git commit -m "fix: 재고 수량 음수 오류 수정 [S14P31S302-87]"
git commit -m "docs: 루트 README 작성 [S14P31S302-430]"
```

### MR 올릴 때

```bash
git push origin feature/be/S14P31S302-439-MongoDB-인덱스-생성
# GitLab에서 MR 생성 → master 대상
# MR 제목: [S14P31S302-439] feat: MongoDB 초기 인덱스 생성
```

---

## 3. Claude에게 물어볼 수 있는 것들

claude.ai 웹에서 Atlassian Rovo MCP를 통해 Jira를 다룰 수 있지만,
**현재 Rovo MCP는 일부 Jira 작업만 지원**합니다.
가능/불가능을 미리 알고 요청하면 시간 낭비를 줄일 수 있습니다.

### 가능한 것

| 요청 예시 | 설명 |
|---|---|
| "이슈 만들어줘" | Jira 이슈 생성 (createJiraIssue 지원) |
| "feature 브랜치 이름 뭐로 해야 해?" | 컨벤션 기반 브랜치명 추천 |
| "커밋 메시지 작성해줘" | 변경 내용 기반 커밋 메시지 작성 |
| "MR 설명 써줘" | MR description 작성 |
| "이번 주 만들어진 이슈 뭐야?" | 이슈 조회 (Rovo Search 기반 — 키워드 검색 형태이며 결과가 부정확할 수 있음) |

### 불가능한 것 (Rovo MCP 미지원 — 웹에서 직접 처리)

| 요청 | 대안 |
|---|---|
| "S14P31S302-439 완료 처리해줘" | 이슈 상태 변경 (transitionJiraIssue 미지원) → Jira 웹에서 직접 변경 |
| "JQL로 이번 스프린트 미완료 이슈 뽑아줘" | JQL 검색 (searchJiraIssuesUsingJql 미지원) → Jira 보드 사용 |
| "S14P31S302-440 의 subtask 보여줘" | subtask 상세 조회 미지원 → Jira 웹에서 확인 |

> Rovo MCP 가 추후 업데이트되면 가능 항목이 늘어날 수 있습니다.

---

## 4. Claude 대화 활용 가이드

같은 프로젝트 하위에서 새 대화를 열면 **프로젝트 파일이 자동으로 컨텍스트에 포함**됩니다.
대화 길이가 너무 길어지면 응답 품질이 저하되므로, 주제별로 대화를 나누는 편이 효율적입니다.

### 주제별 대화 분리 권장

| 주제 | 활용 |
|---|---|
| BE 구현 / 아키텍처 의사결정 | 전용 대화 — ADR 논의, 정책 결정, 코드 구조 검토 |
| Git / Jira 관리 | 전용 대화 — 브랜치/커밋/MR 작성, 이슈 정리 |
| 기타 작업 (FE 검토, 문서 정리 등) | 별도 대화 — 컨텍스트 오염 방지 |

### 팁
- 결정사항은 **ADR로 빠지자마자 대화 종료** 후 새 대화 시작 (다음 대화는 ADR 컨텍스트만 들고 시작)
- 미해결 이슈는 한 줄로 정리해 다음 대화 첫 메시지에 붙여넣기

---

## 5. Claude Code 연동 방식

claude.ai 웹 대화는 텍스트 중심, **Claude Code는 파일 시스템 직접 조작**이 가능합니다.
역할을 나눠 쓰면 둘의 강점을 모두 살릴 수 있습니다.

### 역할 분리

| 도구 | 담당 |
|---|---|
| **claude.ai 대화** | 의사결정, 정책 논의, 문서화 (ADR / 명세) |
| **Claude Code** | 코드 작업, 파일 생성/수정, 테스트 실행 |
| 결과 동기화 | Claude Code 작업 완료 후 `docs/project/` 파일을 claude.ai 프로젝트에 업로드 |

### 워크플로

```
1. claude.ai 대화에서 방향 확정
   → 결정사항 ADR 또는 docs/project/ 에 기록

2. Claude Code 프롬프트 작성
   → claude.ai 가 "Claude Code 작업 지시서" 형태로 작성해 줌

3. Claude Code 에서 실행
   → 코드 변경, 파일 생성, 테스트 등

4. 결과 요약을 claude.ai 대화에 붙여넣기
   → 변경된 파일 / 핵심 변경 내용 / 검증 결과

5. 문서 변경 시 프로젝트 파일 업로드로 동기화
   → docs/project/*.md 가 SSOT 역할이므로 claude.ai 프로젝트에도 최신 반영
```

### 효과
- claude.ai 가 코드 직접 작성으로 컨텍스트 낭비하지 않음
- Claude Code 가 일관된 지시서로 작업 → 의도 이탈 최소화
- 결정 → 구현 → 문서 동기화가 한 흐름으로 묶임

---

## 6. Jira 티켓 작성 기준

### 티켓 분해 단위
- **기능 단위**로 parent 티켓을 만든다
- API 단위는 **subtask로 세분화**

```
[BE] Inventory SKU 도메인 API 보강                ← parent (작업)
  ├── GET /inventory/stock 파라미터 추가          ← subtask
  └── GET /inventory/stock/{sku_id} 신설          ← subtask
```

### Story Point 기준

| SP | 기준 | 예시 |
|---|---|---|
| 1pt | 단순 파라미터 추가, 필드 추가 | 응답에 `display_name` 추가 |
| 2pt | 신규 endpoint 1개 | `GET /scope/zones` 추가 |
| 3pt | 복잡한 로직 포함 신규 endpoint | FEFO 위반 감지 포함 `/internal/scan/result` |
| 5pt | 여러 endpoint + 비즈니스 로직 복합 | 알림 스케줄러 (스케줄 + Redis 상태 + Change Stream) |

> 티켓 생성 시 SP / 담당자 / 부모 이슈를 함께 채우면 보드에서 즉시 추적 가능.

---

## 7. Jira 상태 관리 규칙

| 시점 | 액션 |
|---|---|
| 작업 시작 즉시 | **진행 중**으로 변경 |
| 작업 완료 즉시 | **완료**로 변경 |
| 그 외 | 대기 / 백로그 유지 |

> **원칙**: Jira 상 진행 중 작업이 없으면 실제 작업도 없는 것으로 간주.
> 상태가 늦게 반영되면 다른 팀원이 동일 작업을 가져갈 수 있다.

상태 변경은 Rovo MCP 미지원이므로 **Jira 웹에서 직접** (§3 참조).

---

## 8. 스프린트 운영 규칙

- 스프린트 **시작 전**에 작업 범위를 최대한 정의한다 (기획·설계 동시 진행 금지)
- 스프린트 **중간 이슈 추가는 최소화** — 한 스프린트의 SP 합이 흔들리지 않도록
- 불가피한 추가 시 **팀 공유 후 등록** (Mattermost / 데일리 미팅)

> 회고 시점에 "왜 SP 가 늘었는가" 추적이 어려워지므로 추가/취소는 모두 코멘트로 사유를 남긴다.

---

## 9. 현재 주요 미완료 이슈 (해야 할 일)

> Claude에게 "S14P31S302 해야 할 일 목록 보여줘" 라고 하면 최신 목록을 볼 수 있습니다.

| 이슈 | 내용 | 담당 |
|------|------|------|
| S14P31S302-410 | [QA] 엔드투엔드 시나리오 테스트 | 미배정 |
| S14P31S302-417 | [QA] 성능 검증 | 미배정 |
| S14P31S302-423 | [INFRA] 배포 | 미배정 |
| S14P31S302-426 | [QA] 시연 준비 | 미배정 |
| S14P31S302-429 | [FE] README 작성 | 미배정 |
| S14P31S302-432 | [INFRA] 초기 데이터 세팅 | 강동휘 |
| S14P31S302-440 | [BE] HW 팀 측정값 DB 반영 | 강동휘 |

---

## 10. 자주 쓰는 Git 명령어

```bash
# 브랜치 목록 확인
git branch -a

# 최신 master 반영 (작업 중 최신화)
git fetch origin
git rebase origin/master

# 작업 완료 후 push
git push origin feature/be/S14P31S302-xxx-작업내용

# 잘못된 커밋 메시지 수정 (push 전)
git commit --amend -m "fix: 올바른 메시지 [S14P31S302-42]"
```