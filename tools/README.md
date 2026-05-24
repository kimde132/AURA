# tools/

통합 작업(`chore/post-demo-consolidation`)에 쓰이는 일회성/반복 유틸 모음.

## 셋업

```powershell
# Windows (PowerShell)
python -m venv tools\venv
tools\venv\Scripts\Activate.ps1
pip install -r tools\requirements.txt
```

```bash
# Linux/macOS
python3 -m venv tools/venv
source tools/venv/bin/activate
pip install -r tools/requirements.txt
```

## 디렉토리

- `scripts/` — 변환·추출 유틸 (PDF 렌더, STEP→glTF 등)
- `scratch/` — 결과물 보관 (gitignored, 임시 산출물)
- `venv/` — Python 가상환경 (gitignored)
