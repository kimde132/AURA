# Intelligent Shelf Monitoring & Action Analysis System

> **이 디렉토리(`action_recognition/`)의 범위 — 우리 자체 AI/CV pipeline.**
> 사람 감지·접근 인식·행동 분석 (YOLOX-S + VLM). 결과를 DCA `/event/access` 로 push.
>
> 박스의 barcode/expiry 인식은 **외부 enterprise SSS** (paymentinapp.iptime.org:9000) 가
> 별도로 담당 — 본 디렉토리에 코드 없음. SSS client만 [edge/device_control_api/app/clients/analysis_server.py](../edge/device_control_api/app/clients/analysis_server.py) 에 있음.
>
> 즉 광의의 "vision/scan" 영역 중 *사람 측 인식*만 `action_recognition/`, *박스 측 인식*은
> SSS (외부) 가 담당. 분류 모호함은 backlog — 향후 self-deploy SSS 통합 시
> `ai/` 디렉토리로 재구성 검토.

이 프로젝트는 **YOLOX-S** 기반의 실시간 객체 탐지/추적과 **NVIDIA Cosmos-Reason2-2B** VLM(Vision-Language Model)을 결합하여, 특정 plotter(사람이 실제로 접근하는 선반/작업대 단위) 내에서의 사용자 행동을 정밀하게 분석하고 결과를 데이터화하는 지능형 시스템입니다.

## 🚀 주요 기능

1.  **실시간 모니터링 및 추적**: YOLOX-S 모델을 사용하여 사람을 실시간으로 감지하고, 내장된 IOU Tracker를 통해 고유 ID를 부여하여 추적합니다.
2.  **대화형 구역 설정 (Interactive UI)**:
    *   **Approach Plotter**: 사람이 선반/작업대 단위에 접근했는지, 체류하는지를 판단하는 영역.
    *   **Shelf Area**: 분석 대상이 되는 선반의 전체 영역.
    *   **Sections**: 선반 내의 세부 구역들(드래그를 통해 다중 설정 가능).
3.  **지능형 녹화 및 분석 파이프라인**:
    *   감지 구역 내 3초 이상 체류 시 분석 대상(`ACCESS`)으로 확정.
    *   이탈 시 **5 FPS**로 녹화된 영상을 VLM 모델에 전달하여 분석.
    *   [FIX] 동영상 샘플링 시 메타데이터 유무에 상관없이 프레임 기반 샘플링(`nframes`)을 수행하여 분석 정확도 향상.
4.  **데이터 자동화**: 분석 결과를 비디오 파일명과 매칭하여 JSON 형식으로 자동 저장.

---

## 🛠️ 설치 및 환경 설정

### 1. 요구 사항
*   **OS**: Windows 10/11 또는 Linux
*   **Python**: **3.11.x** 권장 (기타 버전 사용 시 호환성 이슈가 발생할 수 있음)
*   **GPU (강력 권장)**: NVIDIA GPU (VRAM 12GB 이상 권장, 최소 8GB 이상)
    *   VLM 모델(`Cosmos-Reason2-2B`) 로딩 시 약 5~8GB의 VRAM이 소요됩니다.

### 2. 가상환경 구축 및 패키지 설치
이 프로젝트는 **Python 3.11** 환경에서 최적화되어 있습니다. 아래 단계에 따라 가상환경을 생성하세요.

**Step A: Python 3.11 설치 확인**
*   [Python 3.11.9 다운로드](https://www.python.org/downloads/release/python-3119/) (설치 시 'Add Python to PATH' 체크 필수)

**Step B: 가상환경 생성 (가장 잘 되는 방법 선택)**
```cmd
:: 1. py 런처가 있는 경우
py -3.11 -m venv venv_311

:: 2. python3.11 명령어가 등록된 경우
python3.11 -m venv venv_311

:: 3. (권장) 설치 경로를 직접 지정하는 경우 (가장 확실함)
%LocalAppData%\Programs\Python\Python311\python.exe -m venv venv_311
```

**Step C: 가상환경 활성화 및 패키지 설치**
```cmd
:: 1. 가상환경 활성화
venv_311\Scripts\activate

:: 2. 버전 확인 (반드시 3.11.x 가 나오는지 확인하세요)
python -V

:: 3. 필수 패키지 설치 (프로젝트 루트 디렉토리 기준)
pip install --upgrade pip
pip install yolox --no-deps
pip install -r ai/requirements.txt

:: gpu 사용을 위한 torch 재설치
pip uninstall -y torch torchvision
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

> [!TIP]
> **PyTorch CUDA 버전 확인**: GPU를 사용하려면 해당 환경의 CUDA 버전과 호환되는 PyTorch가 설치되어야 합니다. (기본적으로 `requirements.txt`에 포함되어 있으나, 필요시 [PyTorch 공식 홈페이지](https://pytorch.org/)에서 설치 명령어를 확인하세요.)

### 3. Hugging Face 모델 접근 권한 설정
이 시스템은 `nvidia/Cosmos-Reason2-2B` 모델을 사용하며, 이는 승인이 필요한 **Gated Repo**입니다.
1. [Hugging Face](https://huggingface.co/nvidia/Cosmos-Reason2-2B) 접속 및 로그인 후 **라이선스 승인(Access Request)**을 완료하세요.
2. [Settings > Tokens](https://huggingface.co/settings/tokens)에서 **Read** 권한이 있는 Access Token을 발급받으세요.
3. 터미널에서 로그인하여 인증을 완료합니다:
   ```cmd
   hf auth login
   :: 발급받은 토큰을 붙여넣기 (마우스 우클릭)
   ```

---

## 🖥️ 사용 방법

### 시스템 실행
```cmd
python ai/detector.py
```

### 구역 설정 (Settings Flow)
1. 화면 좌측 상단의 **`SETTINGS`** 버튼을 클릭합니다.
2. **Step 1 (Approach Plotter)**: 사람이 접근할 선반/작업대 구역을 드래그합니다. (파란색 박스)
3. **Step 2 (Shelf Area)**: 분석 대상인 선반 전체를 드래그합니다. (흰색 박스)
4. **Step 3 (Sections)**: 선반 내의 세부 구역들을 원하는 위치에 드래그하여 여러 개 그립니다. (초록색 박스, Sec 1, 2... 자동 명명)
5. **Step 4 (Confirm)**: 화면의 **`CONFIRM`** 버튼을 눌러 설정을 완료하면 실시간 탐지가 시작됩니다.

---

## 📂 결과 및 데이터
*   **영상 저장**: `ai/recordings/person_[ID]_[시간].mp4` (5 FPS)
*   **분석 결과**: `ai/results/person_[ID]_[시간].json`
    *   `section`: 상호작용한 섹션 번호
    *   `action`: `pickup`(꺼냄), `restock`(채워넣음), `None`(단순 접근)

---

## ⚠️ 트러블슈팅
*   **CUDA Error**: GPU 메모리가 부족할 경우 `vlm.py`에서 `torch_dtype=torch.float16` 대신 `load_in_4bit=True`
 (bitsandbytes 설치 필요) 등을 고려해야 할 수 있습니다.
*   **Model Access Error**: Hugging Face 승인이 완료되지 않았거나 로그인이 풀린 경우 발생합니다. `huggingface-cli login`을 다시 수행하세요.
