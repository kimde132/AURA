# AURA Git & Jira 컨벤션

> 팀 구성: 백엔드(be), 프론트엔드(fe), AI(ai), 하드웨어(hw)

---

## 1. 브랜치 전략

현재 배포 서버가 `master` 하나이므로 `feature → master` 단일 흐름으로 유지한다.

### 브랜치 구조

```
master                                      ← 배포 브랜치 (Jenkins 연동)
├── feature/be/S14P31S302-42-로그인-API-구현
├── feature/fe/S14P31S302-43-로그인-UI
├── feature/ai/S14P31S302-55-YOLO-모델-연동
├── feature/hw/S14P31S302-61-MQTT-통신-구성
└── hotfix/be/S14P31S302-99-JWT-만료-오류
```

### 규칙

| 브랜치 | 설명 | merge 대상 |
|--------|------|-----------|
| `master` | 배포 브랜치. **직접 push 금지** | — |
| `feature/{파트}/S14P31S302-이슈번호-설명` | 기능 개발 | `master` |
| `hotfix/{파트}/S14P31S302-이슈번호-설명` | 긴급 버그 수정 | `master` |

> **핵심**: `master`에 직접 커밋하지 않는다. 모든 작업은 `feature` 브랜치에서 시작하고 MR로 머지한다.

---

## 2. 커밋 메시지 컨벤션

### 형식

```
{type}: {subject} [S14P31S302-이슈번호]
```

- **type**: 변경 종류 (아래 목록 참고)
- **subject**: 한국어, 동사로 시작, 마침표 없음, 50자 이내
- **이슈 번호**: Jira 이슈 있을 때만 붙임. 없으면 생략

### 예시

```
feat: 로그인 API 구현 [S14P31S302-42]
fix: 재고 수량 음수 오류 수정 [S14P31S302-87]
docs: API 엔드포인트 목록 추가
refactor: FEFO 차감 로직 분리 [S14P31S302-112]
chore: requirements.txt 패키지 추가
```

### type 목록

| type | 설명 |
|------|------|
| `feat` | 새로운 기능 추가 |
| `fix` | 버그 수정 |
| `refactor` | 리팩토링 (기능 변화 없음) |
| `docs` | 문서 수정 |
| `test` | 테스트 코드 추가/수정 |
| `chore` | 빌드, 설정, 패키지 등 잡무 |
| `style` | 코드 포맷 등 스타일만 변경 |
| `perf` | 성능 개선 |

---

## 3. Jira 연동

커밋 메시지나 MR 제목에 `S14P31S302-123` 형태가 있으면 Jira 이슈에 자동 링크된다.

### 흐름

```
Jira에서 이슈 확인 (또는 생성)
    ↓
브랜치 생성: feature/be/S14P31S302-42-로그인-API-구현
    ↓
커밋: feat: 로그인 API 구현 [S14P31S302-42]
    ↓
MR 생성 → master 머지
    ↓
Jira 이슈에 자동 연결됨
```

---

## 4. MR 규칙

- `feature → master` 머지는 MR 필수
- Merge commit 방식 사용 (현행 유지)
- MR 제목 형식: `[S14P31S302-42] feat: 로그인 API 구현`
- 파트 내 최소 1명 리뷰 권장. 혼자 개발 중인 파트는 self-merge 허용

---

## 5. 빠른 참고

```bash
# 작업 시작
git switch master
git pull origin master
git switch -c feature/be/S14P31S302-42-로그인-API-구현

# 커밋
git commit -m "feat: 로그인 API 구현 [S14P31S302-42]"

# MR 전 최신화
git fetch origin
git rebase origin/master

# push
git push origin feature/be/S14P31S302-42-로그인-API-구현
```