# Landing Page 사진 자산 (인벤토리)

발표용 랜딩 페이지의 사진 인벤토리입니다.

관련 계획서: [`frontend/docs/presentation/landing_page_plan.md`](../../docs/presentation/landing_page_plan.md) §9 L-7

## 사용 방법

이 폴더의 파일은 페이지에서 `<img src="/landing/파일명">`으로 직접 참조됩니다. Vite의 `public/` 하위라 빌드 시 `dist/landing/`로 그대로 복사됩니다.

## 명명 규칙

`<카테고리>-<설명>.<확장자>` (영문 소문자 + 하이픈)

| 카테고리 prefix | 의미 |
|---|---|
| `plotter-` | 플로터 하드웨어 (CAD 렌더링·실 사진) |
| `ai-` | AI 비전 디텍션 라이브 캡처 |
| `dashboard-` | AURA 대시보드 UI 스크린샷 |
| `team-` | 팀·작업장 사진 |
| `usecase-` | 적용 사례 (병원·창고 등) |

## 인벤토리 (2026-05-24 기준, 24장)

권장 (★★★ > ★★ > ★) / 보조 (·) / 비추 (✗)

### Plotter (하드웨어, 9장)

| 파일 | 내용 | 사용 위치 | 우선 |
|---|---|---|---|
| `plotter-isometric.png` | CAD 아이소메트릭 — 전체 구조 한눈에, 가장 인상적 | **Hero 우측** | ★★★ |
| `plotter-front.png` | CAD 정면 (카메라+가로 레일+선반 부착) | How it works "설치" | ★ |
| `plotter-axis-mechanism.png` | CAD Z축+X축 가동부 측면 | How it works "이동" | ★ |
| `plotter-camera-head.png` | CAD 카메라 헤드 클로즈업 (X축 슬라이드) | How it works "이동" 보조 | · |
| `plotter-camera-module.png` | CAD 카메라 모듈 단독 클로즈업 | Features "AI 비전" 보조 | · |
| `plotter-real-mount.png` | 실제 카메라·레일 설치 사진 (테이블) — *실 존재 증명* | How it works "실 작동" | ★★ |
| `plotter-front-dark.png` | CAD 정면 어두운 톤 (정면 중복) | 미사용 | · |
| `plotter-back.png` | CAD 뒷면 (모터·Z레일) | 미사용 | · |
| `plotter-side.png` | CAD 측면 단면 | 미사용 | · |

### AI 디텍션 (라이브 캡처, 3장)

| 파일 | 내용 | 사용 위치 | 우선 |
|---|---|---|---|
| `ai-shelf-grab-detection.png` | 사람이 박스 잡는 액션 + YOLO/MediaPipe FPS + S-1/S-2 박스 디텍션 | Features **"실시간 감지"** | ★★★ |
| `ai-yolo-pose-livingroom.png` | YOLO+MediaPipe Pose, 사람·plotter-001 동시 디텍션 | Features "AI 행동 인식" | ★★ |
| `ai-approach-confirmed.png` | Plotter State `APPROACH_CONFIRMED` + Dwell/Overlap 신뢰도 | Features "이상 접근 감지" | ★★ |

### Dashboard (UI, 9장)

| 파일 | 내용 | 사용 위치 | 우선 |
|---|---|---|---|
| `dashboard-main.png` | 메인 화면 (KPI 4카드 + Top 5 + 유통기한 + 관심 리스트) | Features **"권한별 대시보드"** | ★★★ |
| `dashboard-sku-list.png` | SKU 목록 (상태 뱃지·재공급 요청) | Features "재고 추적" | ★ |
| `dashboard-zone-overview.png` | Zone 상태 개요 (Zone A/B/C 카드) | Features "공간 추적" | ★ |
| `dashboard-zone-detail.png` | Zone 상세 (Sec 카드 + FEFO 준수율 + 최근 이벤트) | 보조 슬라이드 | · |
| `dashboard-section-detail.png` | Section 상세 (재스캔/보충 + Last Scan + 관련 알림) | 보조 | · |
| `dashboard-operational-stats.png` | 운영 통계 (Donut + KPI 추이 + Zone 활동 + SKU 소비량) | Features "운영 인사이트" | ★ |
| `dashboard-operational-report.png` | 운영 리포트 (PDF 형식) | 보조 (PDF 다운로드 어필 시) | · |
| `dashboard-alerts.png` | 알림 목록 (비정상 접근·유통기한·재고 부족·FEFO 위반 4분류) | Features "FEFO/이상 알림" | ★ |
| `dashboard-sku-list-canva.png` | SKU 목록인데 Canva AI 툴팁 오버레이 | ✗ 비추 (`dashboard-sku-list.png` 대체) | ✗ |

### Use Case (1장)

| 파일 | 내용 | 사용 위치 | 우선 |
|---|---|---|---|
| `usecase-medical-boxes.jpeg` | Medtronic 의료 박스 6개 정렬 (REF/LOT/유통기한 라벨) — *병원 도메인 직접 증명* | Use Cases **병원 탭** | ★★★ |

### Team (2장)

| 파일 | 내용 | 사용 위치 | 우선 |
|---|---|---|---|
| `team-group.jpg` | 팀 외부 단체 사진 (4–5명). 원본 세로 유지, **회전 X**. 와이드 배너로 상하 크롭(`object-fit: cover` + 와이드 컨테이너), `object-position`으로 얼굴 위치 미세조정. 정확 비율은 마크업 시 조정 | Footer 배너 / 미니 Team 섹션 | ★★ |
| `team-fabrication.jpg` | 작업장 부품 가공 (manual lathe). 동일 처리 (와이드 배너 + 상하 크롭) | About/Team (옵션) | · |

## 섹션별 사용 사진 요약 (마크업 진입 시 참조)

| 섹션 | 사진 |
|---|---|
| Hero (우측) | `plotter-isometric.png` |
| Problem | (사진 0 — 아이콘 + 텍스트 카드) |
| How it works 단계 | `plotter-front.png` → `plotter-axis-mechanism.png` → `plotter-real-mount.png` |
| Features (4–5 카드) | `ai-shelf-grab-detection.png` · `dashboard-alerts.png` · `dashboard-main.png` · `dashboard-operational-stats.png` · `ai-approach-confirmed.png` |
| Use Cases 병원 탭 | `usecase-medical-boxes.jpeg` |
| Use Cases 물류창고 탭 | (와이어프레임 보조 또는 `dashboard-zone-overview.png`) |
| Footer/Team | `team-group.jpg` (회전 처리 후) |

## 와이어프레임 자산 (보조)

`frontend/public/images/wireframes/default/` 와 `dhl/` 각 13장 보유. 메인은 실 스크린샷, 필요 시 보조.

## 권장 사양 (향후 추가 자산용)

- 형식: JPG (실사 사진) / PNG (스크린샷·CAD)
- 해상도: Hero 1600px+, 카드 800px+
- 용량: 1MB 이하 (TinyPNG·Squoosh 압축)
- 종횡비: Hero 16:9 또는 4:3, 카드 1:1 또는 4:3
- 파일명: 영문 소문자 + 하이픈, 한글·공백 회피

## 크롭·회전 처리 방침

파일 자체는 수정하지 않습니다. 마크업 단계에서 CSS로 처리:

| 케이스 | 처리 |
|---|---|
| 세로로 긴 사진을 와이드 배너로 (`team-*.jpg`) | `object-fit: cover` + 와이드 `aspect-ratio` 컨테이너 → 상하 자동 크롭. `object-position: center 30%` 등으로 얼굴/주제 위치 미세 조정 (BK 결정 — 회전 X, 상하 크롭) |
| 카드 영역에 비율 안 맞는 사진 | `object-fit: cover` + 카드 비율(1:1 또는 4:3)로 자동 크롭 |
| 회전 필요 (드물) | `transform: rotate(N deg)` |

실 파일 회전·크롭이 필요하면 BK가 별도 도구로 수정 후 동일 파일명으로 덮어쓰기 — 단 현재 결정으론 CSS 처리로 충분.
