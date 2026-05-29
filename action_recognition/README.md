# action_recognition

자체 AI/CV pipeline — 고정 카메라로 사람 감지·접근 인식·행동 분석 (YOLOX-S + MediaPipe Pose + VLM).
결과를 DCA `/event/access` 로 push.

> 박스의 barcode/expiry 인식은 **외부 enterprise SSS** (your-sss-host.example.com:9000) 가
> 별도로 담당 — 본 디렉토리에 코드 없음. SSS client만 [`edge/device_control_api/app/clients/analysis_server.py`](../edge/device_control_api/app/clients/analysis_server.py) 에 있음.

## 실행

진입점: `main.py`.
설치·실행·평가·트러블슈팅 가이드는 모두 [`docs/action_recognition/`](../docs/action_recognition/) 에 있습니다.

- 빠른 시작: [`docs/action_recognition/01_quick_start.md`](../docs/action_recognition/01_quick_start.md)
- 명령어 레퍼런스: [`docs/action_recognition/03_command_guide.md`](../docs/action_recognition/03_command_guide.md)
- 트러블슈팅: [`docs/action_recognition/05_troubleshooting.md`](../docs/action_recognition/05_troubleshooting.md)
- 전체 인덱스: [`docs/action_recognition/00_AI_README.md`](../docs/action_recognition/00_AI_README.md)

## 디렉토리 범위

| 영역 | 위치 |
|---|---|
| 진입점 | `main.py`, `pipeline/pipeline.py` |
| 감지/인식 | `detectors/`, `logic/`, `tools/vlm.py` |
| 설정/캘리브레이션 | `config/` |
| 외부 연동 | `api/device_control.py`, `api/settings_sync.py` |
| 평가/실험 | `evaluation/`, `tools/calibration_tool.py` |
| 시뮬레이터 | `sim/` ([`sim/README.md`](sim/README.md)) |
| 모델 가중치 | `weights/` |
| 런타임 산출물 (gitignored) | `logs/runs/`, `recordings/`, `results/` |
