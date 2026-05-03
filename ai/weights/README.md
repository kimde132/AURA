# YOLOX-s weights

Place the YOLOX-s checkpoint here before running `python main.py`.

Expected YOLOX file:

```text
AI/weights/yolox_s.pth
```

Alternative supported location:

```text
AI/yolox_s.pth
```

Expected MediaPipe Pose Landmarker Full file:

```text
AI/weights/pose_landmarker_full.task
```

Alternative supported location:

```text
AI/pose_landmarker_full.task
```

The detector loads YOLOX-s through the official `yolox` package and keeps the existing project interface:

```python
PersonDetector.detect(frame) -> list[Detection]
```

The rest of the pipeline can continue using the same `Detection(class_name="person", bbox=BBox(...), confidence=...)` format.

On Windows, installing `yolox` through `pip install -r requirements.txt` can fail while building old ONNX export dependencies. For webcam inference, install the YOLOX package itself without those export dependencies:

```powershell
cd AI
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\pip.exe install yolox --no-deps
```
