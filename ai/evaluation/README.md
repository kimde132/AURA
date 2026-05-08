# Ground Truth CSV 작성 가이드

이 디렉토리는 AI 모니터링 정확성 평가에 사용할 정답지 CSV를 관리하는 곳입니다.

파이프라인 실행 결과는 run 폴더의 `prediction_log.csv`에 저장되고, 사람이 작성한 정답지는 이 디렉토리의 `ground_truth_*.csv` 파일에 저장합니다. 이후 `evaluate_predictions.py`로 두 파일을 비교해 정확성 지표를 계산할 수 있습니다.

## 파일 구성

- `ground_truth_template.csv`: 새 정답지를 만들 때 복사해서 사용할 기본 템플릿
- `ground_truth_normal.csv`: 일반 동작 시나리오 예시
- `ground_truth_occlusion.csv`: 가림 또는 일부 occlusion 시나리오 예시
- `ground_truth_fast_motion.csv`: 빠른 움직임 시나리오 예시
- `ground_truth_false_positive.csv`: 오탐 방지 시나리오 예시
- `ground_truth_stress.csv`: 복잡하거나 연속 동작이 있는 스트레스 테스트 예시
- `ground_truth_idle.csv`: 사람이 없거나 아무 이벤트가 없는 idle 시나리오 예시
- `evaluate_predictions.py`: `prediction_log.csv`와 정답지 CSV를 비교하는 평가 스크립트

## CSV 컬럼 설명

- `scenario`: 시나리오 이름입니다. 예: `normal`, `occlusion`, `fast_motion`, `false_positive`, `stress`, `idle`
- `video_path`: 테스트 영상 경로입니다. 상대 경로나 절대 경로 모두 사용할 수 있습니다.
- `start_sec`: 정답 구간 시작 시간입니다. 단위는 초입니다.
- `end_sec`: 정답 구간 종료 시간입니다. 단위는 초입니다.
- `event_type`: 기대 이벤트입니다. 예: `ENTER`, `APPROACH_CONFIRMED`, `EXIT`, `NO_EVENT`
- `expected_section`: 기대되는 단일 section입니다. 정답 section이 없으면 반드시 `NONE`으로 적습니다.
- `expected_candidate_sections`: 후보 section 목록입니다. JSON 배열 문자열 형태를 권장합니다. 예: `["Sec 1","Sec 2"]`
- `expected_fallback`: fallback 발생 기대 여부입니다. `true`, `false`, `NONE` 중 하나를 사용합니다.
- `note`: 사람이 읽기 위한 메모입니다.

## 작성 규칙

- 실제 영상이 준비되기 전까지는 예시 시간 구간을 그대로 두고, 영상 확보 후 사람이 직접 `start_sec`, `end_sec`를 수정합니다.
- `expected_section`이 없는 구간은 빈칸 대신 `NONE`을 사용합니다.
- `expected_candidate_sections`가 없는 구간은 `[]`로 적습니다.
- 후보 section이 여러 개면 JSON 배열 문자열로 적습니다.

예:

```csv
expected_section,expected_candidate_sections
Sec 2,"[""Sec 2"",""Sec 1""]"
NONE,[]
```

CSV 안에서 큰따옴표가 들어가는 JSON 배열은 위 예시처럼 `""`로 escape해야 합니다.

## 평가 실행 예시

`ai` 디렉토리에서 실행하는 경우:

```bash
python evaluation/evaluate_predictions.py \
  --pred logs/runs/2026-05-08_15-30-20_normal/prediction_log.csv \
  --gt evaluation/ground_truth_normal.csv \
  --output logs/runs/2026-05-08_15-30-20_normal/evaluation_result.json
```

평가 스크립트는 `timestamp_sec` 기준으로 prediction row를 정답 구간에 매칭합니다. 따라서 정답지의 `start_sec`, `end_sec` 값은 평가 품질에 직접 영향을 줍니다.

## 현재 평가 지표

- `candidate_hit_rate`: 정답 section이 후보 section 목록 안에 포함된 비율
- `top1_accuracy`: top section이 정답 section과 일치한 비율
- `false_positive_count`: 정답 section이 `NONE`인데 section이 예측된 구간 수
- `false_negative_count`: 정답 section이 있는데 후보 section이 하나도 나오지 않은 구간 수
- `fallback_match_rate`: `expected_fallback=true`인 구간에서 fallback이 실제로 발생한 비율

`expected_section=NONE`인 구간은 `candidate_hit_rate`와 `top1_accuracy` 계산에서 제외됩니다.

## 테스트 영상 녹화

테스트 영상은 `ai/record.py`로 녹화할 수 있습니다. `main.py`와 마찬가지로 OpenCV `VideoCapture`를 사용하며, 지정한 해상도와 FPS를 카메라에 요청한 뒤 `mp4v` 코덱으로 mp4 파일을 저장합니다.

기본 실행 예시:

```bash
python record.py --camera-index 0 --output test_videos/normal.mp4 --duration 180 --fps 30 --width 1280 --height 720
```

시나리오 이름으로 파일명을 자동 생성하는 예시:

```bash
python record.py --scenario-name normal --duration 180 --fps 30 --width 1280 --height 720 --countdown 3
```

자동 생성 결과 예시:

```text
test_videos/normal_20260508_153000.mp4
test_videos/normal_20260508_153000.json
```

녹화 중 preview 창에는 녹화 상태, 경과 시간, 남은 시간, 프레임 수, 목표 FPS와 실제 측정 FPS, 저장 경로가 표시됩니다. `q` 키를 누르면 녹화를 조기 종료합니다.

녹화가 끝나면 스크립트가 저장된 mp4 파일을 OpenCV `VideoCapture`로 다시 열어 총 프레임 수, FPS, 영상 길이를 콘솔에 출력합니다. 같은 이름의 `.json` 파일에는 녹화 시작/종료 시간, duration, fps, width, height, camera index, output path, 실제 측정 FPS가 저장됩니다.
