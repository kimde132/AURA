# GPU 사용 설정 가이드

이 문서는 AI 프로젝트에서 YOLOX-s 사람 탐지를 GPU로 실행하기 위한 PyTorch CUDA 설치 및 확인 방법을 정리한 문서이다.

현재 YOLOX-s detector는 `detectors/person_detector.py`에서 아래 방식으로 장치를 선택한다.

```python
self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
```

따라서 `torch.cuda.is_available()`이 `True`이면 YOLOX-s는 GPU를 사용하고, `False`이면 CPU를 사용한다.

---

## 1. 현재 확인된 환경

현재 프로젝트 가상환경에서는 아래 상태로 확인되었다.

```text
torch: 2.5.1+cu121
CUDA build: 12.1
CUDA available: True
GPU: NVIDIA GeForce RTX 4050 Laptop GPU
```

---

## 2. GPU 사용 여부 확인

`AI` 폴더에서 아래 명령을 실행한다.

```powershell
.\.venv\Scripts\python.exe -c "import torch; print('torch:', torch.__version__); print('CUDA build:', torch.version.cuda); print('CUDA available:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None')"
```

정상적으로 GPU를 사용 가능한 경우 예시는 다음과 같다.

```text
torch: 2.5.1+cu121
CUDA build: 12.1
CUDA available: True
GPU: NVIDIA GeForce RTX 4050 Laptop GPU
```

CPU만 잡히는 경우는 다음처럼 나온다.

```text
CUDA available: False
GPU: None
```

---

## 3. PyTorch GPU 버전 설치

`requirements.txt`의 `torch`, `torchvision`은 CUDA 버전을 고정하지 않는다. 그래서 새 가상환경에서 `pip install -r requirements.txt`만 실행하면 CPU 버전 PyTorch가 설치될 수 있다.

GPU를 사용하려면 PyTorch CUDA wheel을 별도로 설치한다.

현재 확인된 환경과 같은 CUDA 12.1 빌드를 사용하려면:

```powershell
cd AI
.\.venv\Scripts\pip.exe install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
```

설치 후 다시 확인한다.

```powershell
.\.venv\Scripts\python.exe -c "import torch; print(torch.__version__); print(torch.version.cuda); print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None')"
```

---

## 4. 실행 시 확인되는 로그

`main.py` 실행 시 YOLOX detector가 아래와 같은 로그를 출력한다.

```text
[YOLOX] CUDA available: True
[YOLOX] Device: cuda
[YOLOX] GPU: NVIDIA GeForce RTX 4050 Laptop GPU
```

이 로그가 나오면 YOLOX-s 사람 탐지는 GPU에서 실행 중이다.

다음 로그는 MediaPipe Pose Landmarker 쪽 정보이다.

```text
INFO: Created TensorFlow Lite XNNPACK delegate for CPU.
```

이 로그는 Pose Landmarker가 CPU delegate를 사용한다는 뜻이며, YOLOX-s가 GPU를 쓰는 것과는 별개이다.

---

## 5. 권장 설치 순서

새 환경을 만들 때는 아래 순서를 권장한다.

```powershell
cd AI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\pip.exe install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu121
.\.venv\Scripts\pip.exe install yolox --no-deps
```

마지막으로 GPU 인식을 확인한다.

```powershell
.\.venv\Scripts\python.exe -c "import torch; print(torch.cuda.is_available()); print(torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None')"
```

---

## 6. 참고

- `requirements.txt`는 기본 패키지 목록이다.
- PyTorch CUDA 버전은 PC의 GPU 드라이버, Python 버전, PyTorch 버전에 영향을 받는다.
- 다른 CUDA 버전이 필요하면 PyTorch 공식 설치 페이지에서 맞는 `--index-url`을 확인해야 한다.
- 현재 프로젝트에서는 YOLOX-s가 PyTorch 기반이므로 GPU 사용 여부는 PyTorch CUDA 설정에 의해 결정된다.


