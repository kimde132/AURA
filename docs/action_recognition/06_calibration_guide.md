# Calibration Guide

이 문서는 `action_recognition`의 calibration 구조와 calibration tool 사용법을 설명합니다.

Calibration은 카메라 화면 좌표계에서 plotter와 section의 위치를 정의합니다.

AI 파이프라인은 이 좌표를 기준으로 다음을 수행합니다.

- 사람이 plotter 안에 들어왔는지 판단
- pose keypoint와 section의 관계로 후보 섹션(candidate section) 계산
- person bbox와 section bbox의 overlap fallback 계산
- VLM 분석 전에 active plotter 영역 crop
- 최종 `final_candidate_sections` 결정 보조

## 1. Calibration의 역할

관련 코드:

- `config/calibration_loader.py`
- `logic/plotter_checker.py`
- `logic/section_manager.py`
- `logic/section_score_tracker.py`
- `logic/overlap_sections.py`
- `utils/vlm_crop.py`
- `tools/vlm.py`

### 1.1 plotter enter / exit

`PlotterChecker`는 calibration의 `plotters`를 사용해 사람이 active plotter 안에 있는지 판단합니다.

판단에는 다음 정보가 사용됩니다.

- plotter `points`
- plotter `bbox`
- person bbox 중심점
- person bbox와 plotter bbox overlap ratio

### 1.2 section score

`SectionManager`는 calibration의 `sections`를 로드합니다.

`SectionScoreTracker`는 각 section의 `bbox`를 기준으로 다음을 계산합니다.

- 손목이 section 안에 있는지
- 손목이 section 중심에 가까운지
- 어깨-손목 방향이 section 중심 방향과 맞는지

### 1.3 candidate estimation

session 동안 section score가 누적되고, `CandidateEstimator.finish_session()`에서 `pose_candidate_sections`가 만들어집니다.

calibration이 틀리면 candidate section이 비거나 잘못된 section으로 누적될 수 있습니다.

### 1.4 overlap fallback

`compute_overlap_sections()`는 마지막 person bbox와 section bbox의 겹침을 계산합니다.

VLM이 `search_strategy="scan_overlap_area"`를 반환할 때 overlap section은 `final_candidate_sections` 보정에 사용될 수 있습니다.

### 1.5 VLM crop

`tools/vlm.py`는 VLM 분석 전에 active plotter 기준으로 frame crop을 시도합니다.

`utils/vlm_crop.py`는 calibration의 plotter bbox와 section bbox를 사용해:

- plotter 주변 crop
- crop 내부 section box/label draw
- crop metadata 기록

을 수행합니다.

## 2. 구조 개요

```text
config/calibration.json
  |
  v
config/calibration_loader.load_calibration()
  |
  +--> PlotterChecker
  |      -> plotter enter / exit 판단
  |
  +--> SectionManager
  |      -> section 조회
  |      -> section score 계산 입력
  |
  +--> VLM crop
  |      -> active plotter crop
  |      -> section label draw
  |
  +--> overlap fallback
         -> person bbox와 section bbox overlap 계산
```

## 3. plotter / section 관계

```text
Camera Frame
┌────────────────────────────────────────────┐
│                                            │
│        plotter-001                         │
│      ┌──────────────────────────┐          │
│      │ S-1        S-2           │          │
│      │ ┌──────┐  ┌──────┐       │          │
│      │ │      │  │      │       │          │
│      │ └──────┘  └──────┘       │          │
│      │ S-3        S-4           │          │
│      │ ┌──────┐  ┌──────┐       │          │
│      │ │      │  │      │       │          │
│      │ └──────┘  └──────┘       │          │
│      └──────────────────────────┘          │
│                                            │
└────────────────────────────────────────────┘
```

관계:

- `plotter`는 사람이 접근하는 큰 작업 영역입니다.
- `section`은 inventory scan/search 후보가 되는 하위 영역입니다.
- 각 section은 `plotter_id`로 소속 plotter를 가리킵니다.
- runtime에서는 active plotter에 속한 section만 후보 계산에 사용합니다.

관련 코드:

```python
SectionManager.get_sections(plotter_id)
```

## 4. calibration.json 구조

기본 경로:

```text
config/calibration.json
```

예시:

```json
{
  "plotters": [
    {
      "id": "plotter-001",
      "type": "plotter",
      "points": [[100, 100], [500, 100], [500, 420], [100, 420]]
    }
  ],
  "sections": [
    {
      "id": "S-1",
      "type": "section",
      "plotter_id": "plotter-001",
      "points": [[120, 130], [280, 130], [280, 260], [120, 260]]
    },
    {
      "id": "S-2",
      "type": "section",
      "plotter_id": "plotter-001",
      "points": [[300, 130], [460, 130], [460, 260], [300, 260]]
    }
  ],
  "camera_resolution": {
    "width": 640,
    "height": 480
  }
}
```

주의:

- 저장 파일에는 `points`가 저장됩니다.
- load 시 `points`에서 `bbox`가 계산되어 runtime dict에 추가됩니다.
- `bbox`만 있는 legacy 형태도 loader가 `points`로 보정할 수 있습니다.

## 5. 필드 설명

### plotters

plotter 영역 목록입니다.

필수 필드:

- `id`
- `type`
- `points`

검증 규칙:

- `id`: `plotter-\d{3}` 형식
- `type`: `plotter`
- `points`: 4개 점, 각 점은 `[x, y]` 정수

예:

```json
{
  "id": "plotter-001",
  "type": "plotter",
  "points": [[100, 100], [500, 100], [500, 420], [100, 420]]
}
```

### sections

section 영역 목록입니다.

필수 필드:

- `id`
- `type`
- `plotter_id`
- `points`

검증 규칙:

- `id`: `S-\d+` 형식
- `type`: `section`
- `plotter_id`: 존재하는 plotter id를 참조해야 함
- `points`: 4개 점, 각 점은 `[x, y]` 정수

예:

```json
{
  "id": "S-1",
  "type": "section",
  "plotter_id": "plotter-001",
  "points": [[120, 130], [280, 130], [280, 260], [120, 260]]
}
```

### camera_resolution

calibration을 만든 기준 해상도입니다.

검증 규칙:

- `width`: 양의 정수
- `height`: 양의 정수

현재 `save_calibration()`은 기본값을 저장합니다.

```json
{
  "width": 640,
  "height": 480
}
```

## 6. polygon 기반 구조

calibration은 4개 점 `points`를 기준으로 저장됩니다.

runtime에서는 loader가 `points`에서 `bbox`를 계산합니다.

```text
points
  -> _points_to_bbox()
  -> bbox = [min_x, min_y, max_x, max_y]
```

왜 points를 저장하는가:

- 카메라 화면에서 사용자가 직접 찍은 네 점을 보존할 수 있습니다.
- plotter 내부 판단에서 중심점 polygon check를 사용할 수 있습니다.
- crop/draw 단계에서 실제 지정 영역을 시각적으로 표현하기 좋습니다.

왜 bbox도 사용하는가:

- section score는 bbox 기준으로 계산됩니다.
- plotter overlap ratio는 bbox 기준으로 계산됩니다.
- VLM crop은 plotter bbox를 기준으로 crop box를 만듭니다.
- overlap fallback은 person bbox와 section bbox를 비교합니다.

즉, 저장은 polygon 중심이고 runtime 계산은 polygon과 bbox를 함께 사용합니다.

## 7. plotter 판단 방식

관련 코드:

- `logic/plotter_checker.py`

`select_active_plotter()` 흐름:

```text
person bbox
  -> center point 계산
  -> center point가 plotter polygon 안에 있으면 후보
  -> polygon 후보가 있으면 overlap ratio가 가장 큰 plotter 선택
  -> polygon 후보가 없으면 bbox overlap ratio 기준 후보 선택
```

threshold:

```text
PLOTTER_OVERLAP_THRESHOLD = 0.30
```

overlap ratio:

```text
intersection(person_bbox, plotter_bbox) / person_bbox_area
```

## 8. section 계산 방식

관련 코드:

- `logic/section_manager.py`
- `logic/section_score_tracker.py`

`SectionManager.get_sections(plotter_id)`는 해당 plotter에 연결된 section만 반환합니다.

section score 계산은 section `bbox`를 사용합니다.

사용 정보:

- wrist 위치
- shoulder 위치
- section bbox
- section center

score 요소:

- wrist inside section
- wrist near section center
- arm direction matched

calibration의 section bbox가 틀리면 pose keypoint가 정상이어도 score가 낮게 나옵니다.

## 9. VLM crop과 calibration

관련 코드:

- `tools/vlm.py`
- `utils/vlm_crop.py`

VLM crop 흐름:

```text
event recording mp4
  -> sampled frames
  -> active plotter id
  -> load_calibration()
  -> plotter bbox 기반 crop
  -> crop 안에 section bbox/label draw
  -> VLM 입력
```

crop metadata:

- `vlm_crop_used`
- `vlm_crop_x1`
- `vlm_crop_y1`
- `vlm_crop_x2`
- `vlm_crop_y2`
- `vlm_crop_width`
- `vlm_crop_height`
- `vlm_crop_area_ratio`
- `vlm_crop_section_ids`
- `vlm_crop_fallback_reason`

확인 위치:

- `results/*_candidate_merge.json`
- `vlm_timing_events.csv`

## 10. calibration load 흐름

관련 코드:

- `config/calibration_loader.py`

흐름:

```text
load_calibration()
  |
  +-- config/calibration.json 없음
  |     -> _default_calibration()
  |
  +-- JSON read 실패
  |     -> log warning
  |     -> _default_calibration()
  |
  +-- JSON read 성공
        -> _normalize_calibration()
        -> _is_valid_calibration()
             |
             +-- valid
             |     -> normalized calibration 반환
             |
             +-- invalid
                   -> log warning
                   -> _default_calibration()
```

정규화 단계:

- `points`가 없고 valid `bbox`가 있으면 `points` 생성
- valid `points`가 있으면 `bbox` 계산
- section에는 `plotter_id` 추가/정규화

## 11. validation 규칙

관련 코드:

- `_is_valid_calibration()`
- `_is_valid_plotter()`
- `_is_valid_section()`
- `_is_valid_region()`

검증 항목:

- `camera_resolution` 존재 및 양수 정수
- plotter list 존재 및 1개 이상
- 모든 plotter가 valid
- section list가 list 타입
- 모든 section이 valid
- plotter/section id 전체가 unique
- 모든 section의 `plotter_id`가 실제 plotter id를 참조

ID 규칙:

```text
plotter: plotter-001
section: S-1
```

중요:

- validation 실패 시 예외를 던지지 않고 default calibration으로 fallback합니다.
- `save_calibration()` 중 validation 실패는 `ValueError`를 발생시키며 저장하지 않습니다.

## 12. default calibration fallback

관련 코드:

- `config/sections.py`
- `config/calibration_loader.py`

fallback이 사용되는 경우:

- `config/calibration.json` 없음
- JSON read 실패
- JSON 형식 invalid
- plotter/section id invalid
- camera_resolution invalid
- section의 `plotter_id`가 존재하지 않는 plotter를 참조

default 구조:

- plotter: `plotter-001`
- camera resolution: `640x480`
- sections: `config/sections.py`의 `SECTIONS`

`config/sections.py` 기본 section 예:

```text
A-1, A-2, B-1, B-2
```

주의:

- fallback은 실행을 멈추지 않기 위한 안전장치입니다.
- 실제 카메라 위치와 맞는다는 보장이 없습니다.
- 운영에서는 실제 카메라 기준 `config/calibration.json`을 사용하는 것이 권장됩니다.

## 13. calibration_tool.py 사용 방법

관련 코드:

- `tools/calibration_tool.py`

실행:

```powershell
.\venv\Scripts\python.exe tools\calibration_tool.py
```

기본 카메라 index:

```text
CAMERA_INDEX = 0
```

창 이름:

```text
Plotter / Section Calibration
```

### 버튼

화면 상단 버튼:

- `Add Plotter`
- `Add Section`
- `Save`
- `Reset`
- `Done`

### plotter 생성

1. `Add Plotter` 클릭
2. plotter 영역의 4개 점 클릭
3. prompt에 plotter number 입력
   - 예: `001`
4. 저장되는 id:
   - `plotter-001`

입력 검증:

- 정확히 3자리 숫자
- 중복 id 불가

### section 생성

1. plotter를 먼저 생성
2. `Add Section` 클릭
3. section 영역의 4개 점 클릭
4. tool이 section과 겹치는 plotter를 찾음
5. prompt에 section number 입력
   - 예: `1`
6. 저장되는 id:
   - `S-1`
7. section에 `plotter_id` 자동 부여

section 추가 조건:

```text
section bbox와 plotter bbox overlap / section area >= 0.2
```

관련 상수:

```text
SECTION_PLOTTER_MIN_OVERLAP_RATIO = 0.2
```

### 저장

`Save` 클릭 시:

```text
config/calibration.json
```

에 저장됩니다.

저장 시:

- `points` 저장
- `camera_resolution` 저장
- plotter id 순 정렬
- section id 순 정렬

### 종료

- `Done` 버튼
- 또는 `q` 키

## 14. calibration 검증 명령어

파일 존재 확인:

```powershell
Test-Path config\calibration.json
```

JSON parse 확인:

```powershell
Get-Content config\calibration.json | ConvertFrom-Json
```

plotter 확인:

```powershell
(Get-Content config\calibration.json | ConvertFrom-Json).plotters
```

section 확인:

```powershell
(Get-Content config\calibration.json | ConvertFrom-Json).sections
```

section과 plotter 연결 확인:

```powershell
$cal = Get-Content config\calibration.json | ConvertFrom-Json
$plotterIds = $cal.plotters.id
$cal.sections | Select-Object id, plotter_id, @{Name="plotter_exists";Expression={$plotterIds -contains $_.plotter_id}}
```

camera resolution 확인:

```powershell
(Get-Content config\calibration.json | ConvertFrom-Json).camera_resolution
```

Python loader로 확인:

```powershell
.\venv\Scripts\python.exe -c "from config.calibration_loader import load_calibration; import json; print(json.dumps(load_calibration(), ensure_ascii=False, indent=2))"
```

## 15. calibration 이상 시 발생하는 현상

### outside 오판정

증상:

- 사람이 화면상 plotter 안에 있는데 `plotter_state`가 outside로 유지
- pose inference가 활성화되지 않음

가능한 원인:

- plotter points/bbox가 실제 위치와 다름
- camera resolution 변경
- `PLOTTER_OVERLAP_THRESHOLD`를 넘지 못함

확인:

```powershell
Import-Csv logs\runs\{run}\prediction_log.csv |
  Select-Object -First 50 frame_idx,person_detected,pose_detected,target_pose_fps
```

### candidate section이 비어 있음

증상:

- `pose_candidate_sections=[]`
- `final_candidate_sections=[]`

가능한 원인:

- section bbox가 실제 shelf 위치와 다름
- wrist가 section bbox 근처로 계산되지 않음
- section이 active plotter에 연결되지 않음

확인:

```powershell
Get-Content logs\runs\{run}\prediction_debug_summary.json
Import-Csv logs\runs\{run}\prediction_log.csv |
  Select-Object -First 50 frame_idx,pose_missing_reason,section_score,top_section,candidate_sections
```

### overlap fallback 이상

증상:

- `overlap_sections`가 비어 있음
- `overlap_area_fallback_used=true`
- VLM이 `scan_overlap_area`를 반환했는데 후보가 기대와 다름

가능한 원인:

- section bbox가 실제 위치와 다름
- 마지막 person bbox와 section bbox가 겹치지 않음

확인:

```powershell
Get-ChildItem logs\runs\{run}\results -Filter "*_candidate_merge.json"
```

확인 필드:

- `overlap_sections`
- `overlap_area_fallback_used`
- `final_candidate_sections`

### VLM crop 이상

증상:

- `vlm_crop_used=false`
- crop 영역이 너무 작거나 엉뚱함
- VLM이 section label을 잘못 봄

가능한 원인:

- plotter bbox가 틀림
- section bbox가 crop 밖에 있음
- calibration이 실제 camera frame과 안 맞음

확인:

```powershell
Import-Csv logs\runs\{run}\vlm_timing_events.csv |
  Select-Object event_id,crop_used,crop_area_ratio,crop_width,crop_height,original_width,original_height
```

또는:

```powershell
Get-Content logs\runs\{run}\results\*_candidate_merge.json
```

확인 필드:

- `vlm_crop`
- `vlm_crop_used`
- `vlm_crop_section_ids`
- `vlm_crop_fallback_reason`

### 잘못된 final_candidate_sections

증상:

- 최종 후보가 실제 상호작용 section과 다름

가능한 원인:

- plotter/section calibration 좌표 불일치
- VLM crop이 잘못된 영역을 전달
- overlap fallback이 잘못된 section을 추가
- default calibration fallback 사용

확인 우선순위:

1. `recordings/*.mp4`
2. `config/calibration.json`
3. `results/*_candidate_merge.json`
4. `results/*_final_event.json`
5. `prediction_log.csv`

## 16. 실제 디버깅 흐름

### 1단계: calibration 파일 확인

```powershell
Test-Path config\calibration.json
Get-Content config\calibration.json | ConvertFrom-Json
```

### 2단계: loader 결과 확인

```powershell
.\venv\Scripts\python.exe -c "from config.calibration_loader import load_calibration; import json; print(json.dumps(load_calibration(), ensure_ascii=False, indent=2))"
```

확인 포인트:

- `bbox`가 계산되어 있는가
- `plotter_id`가 연결되어 있는가
- section id가 기대한 `S-1`, `S-2` 형태인가

### 3단계: prediction log 확인

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Import-Csv (Join-Path $run.FullName "prediction_log.csv") |
  Select-Object -First 50 frame_idx,person_detected,pose_detected,target_pose_fps,section_score,top_section,candidate_sections
```

확인 포인트:

- `target_pose_fps`가 0이면 plotter 안으로 판단되지 않은 것일 수 있음
- `section_score`가 낮으면 section bbox 또는 pose visibility 문제 가능
- `candidate_sections`가 계속 비어 있으면 section score 누적 실패 가능

### 4단계: recordings와 비교

```powershell
Get-ChildItem (Join-Path $run.FullName "recordings") -Filter "*.mp4"
```

recording을 열어 실제 손 위치와 section 위치가 맞는지 확인합니다.

### 5단계: VLM crop 확인

```powershell
Import-Csv (Join-Path $run.FullName "vlm_timing_events.csv") |
  Select-Object event_id,crop_used,crop_area_ratio,crop_width,crop_height,original_width,original_height
```

candidate merge 확인:

```powershell
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_candidate_merge.json"
```

## 17. calibration 관련 threshold

### PLOTTER_OVERLAP_THRESHOLD

위치:

```text
config/thresholds.py
```

값:

```text
PLOTTER_OVERLAP_THRESHOLD = 0.30
```

사용 위치:

- `logic/plotter_checker.py`

의미:

- person bbox와 plotter bbox의 overlap ratio가 이 값 이상이면 plotter 후보로 인정
- 단, bbox 중심점이 plotter polygon 안에 있으면 polygon 후보 우선

### EXIT_OVERLAP_THRESHOLD

값:

```text
EXIT_OVERLAP_THRESHOLD = 0.0
```

사용 위치:

- `logic/exit_judge.py`

의미:

- active 상태에서 plotter overlap이 이 값 이하로 내려가면 exit 후보

### SECTION_PLOTTER_MIN_OVERLAP_RATIO

값:

```text
SECTION_PLOTTER_MIN_OVERLAP_RATIO = 0.2
```

사용 위치:

- `tools/calibration_tool.py`

의미:

- section 생성 시 section bbox 면적 중 plotter bbox와 겹치는 비율이 0.2 이상이어야 해당 plotter에 연결

### overlap fallback min_overlap_ratio

값:

```text
min_overlap_ratio = 0.05
```

사용 위치:

- `logic/overlap_sections.py`

의미:

- person bbox와 section bbox의 intersection area가 section area의 5% 이상이면 overlap section으로 인정

## 18. 운영 시 권장 사항

### 실제 카메라 기준으로 calibration

운영 camera index와 실제 설치 각도에서 calibration을 생성합니다.

테스트 영상 또는 다른 해상도 기준 calibration을 그대로 쓰면 좌표가 맞지 않을 수 있습니다.

### 해상도 변경 주의

`camera_resolution`은 calibration 기준 해상도를 의미합니다.

카메라 해상도나 입력 영상 해상도가 바뀌면 기존 좌표가 맞지 않을 수 있습니다.

### calibration 변경 후 테스트

변경 후 최소 확인:

```powershell
.\venv\Scripts\python.exe main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames --log-level INFO
```

결과 확인:

```powershell
$run = Get-ChildItem logs\runs -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-ChildItem (Join-Path $run.FullName "results") -Filter "*_final_event.json"
Get-Content (Join-Path $run.FullName "prediction_debug_summary.json")
```

### gitignore 관계

`config/calibration.json`은 로컬 runtime 설정으로 `.gitignore` 대상입니다.

운영 환경별 calibration이 다를 수 있으므로 repo에 직접 포함하지 않는 것이 현재 정리 방향입니다.

확인:

```powershell
git check-ignore -v config\calibration.json
```

### 변경 전 백업 권장

calibration tool의 `Save`는 `config/calibration.json`을 갱신합니다.

변경 전 백업:

```powershell
Copy-Item config\calibration.json config\calibration.backup.json
```

주의:

- `calibration.backup.json`도 runtime/local 설정으로 git에 포함하지 않는 것을 권장합니다.

## 19. 왜 이렇게 설계했는가

이 시스템은 카메라 화면에서 사람과 shelf/plotter의 관계를 판단합니다.

모델은 사람 bbox와 pose keypoint를 제공하지만, "어느 section과 상호작용했는가"는 화면 좌표계의 영역 정의 없이는 계산할 수 없습니다.

calibration은 이 좌표계 기준을 제공합니다.

설계 의도:

- plotter는 "사람이 접근한 작업 영역"을 정의한다.
- section은 "재고 변화 후보 영역"을 정의한다.
- section은 plotter에 속하므로 active plotter 기준으로 후보 계산 범위를 제한할 수 있다.
- polygon points는 사용자가 찍은 실제 영역을 저장한다.
- bbox는 빠른 overlap, score, crop 계산에 사용한다.
- fallback calibration은 실행 중단을 막지만, 운영 정확도는 실제 calibration에 의존한다.

따라서 calibration은 단순 설정 파일이 아니라 AI 파이프라인의 공간 기준 좌표계입니다.

## 20. 관련 코드 위치

Calibration load/save:

- `config/calibration_loader.py`

Default section:

- `config/sections.py`

Plotter 판단:

- `logic/plotter_checker.py`

Section 조회:

- `logic/section_manager.py`

Section score:

- `logic/section_score_tracker.py`

Overlap fallback:

- `logic/overlap_sections.py`

VLM crop:

- `tools/vlm.py`
- `utils/vlm_crop.py`

Calibration tool:

- `tools/calibration_tool.py`
