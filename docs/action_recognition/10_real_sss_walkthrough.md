# Real SSS Walkthrough — mock 끄고 실제 경로로 시연하기

`2026-05-21` 시연 임시 mock 3건은 모두 env 토글로 분리되어 있다.
SSS 복구 후 또는 개발자 노트북에서 직접 검증하려면 이 문서대로 stub을 끄고 실제 SSS forward 흐름을 돌린다.

> 대상 독자: action_recognition/BE/DCA 개발자, demo 검증자.
> 전제: action_recognition 노트북 단독 실행 절차는 [`01_quick_start.md`](01_quick_start.md) 참고.

## 1. 현재 mock 3건 위치 (2026-05-22 기준)

| Mock | 위치 | env 토글 | 동작 |
|---|---|---|---|
| DCA → SSS HTTP 우회 | [`edge/device_control_api/app/clients/analysis_server.py`](../../edge/device_control_api/app/clients/analysis_server.py) | `SSS_DEMO_STUB` | HTTP 호출 생략, `detected_item_count` 4·3 토글 반환 |
| BE `_map_sku` 강제 매핑 | [`backend/app/services/internal_service.py`](../../backend/app/services/internal_service.py) | `BE_DEMO_STUB` | section_id 1~4 → SKU 강제 매핑 |
| BE Last Scan 토글 | [`backend/app/repositories/inventory_repo.py`](../../backend/app/repositories/inventory_repo.py) | `BE_DEMO_STUB` (paired) | section 1·2 호출 시 "방금 스캔됨" 강제 |

env 기본값 `true` — 운영 EC2의 .env에 명시적으로 false 추가하지 않는 한 mock 켜진 상태 유지.

## 2. Mock 끄기 (운영 EC2)

```bash
# 1) DCA env
echo "SSS_DEMO_STUB=false" | sudo tee -a /home/ubuntu/app/.env.dca
# (실제 키 이름은 운영 환경 컨테이너 env-file 기준으로 확인. 기존 .env 통합 운용이면 한 곳에 추가)

# 2) BE env
echo "BE_DEMO_STUB=false" | sudo tee -a /home/ubuntu/app/.env

# 3) 재기동
sudo docker compose restart backend device_control
```

검증:

```bash
sudo docker logs --tail 30 backend | grep -i 'demo\|stub'
sudo docker logs --tail 30 device_control | grep -i 'demo\|stub'
# stub 로그(`[SSS DEMO STUB] ...`) 가 더 이상 안 찍히면 OK
```

## 3. Mock 끄기 (개발자 노트북, action_recognition 단독)

action_recognition 단독 실행은 DCA·BE 호출 자체를 끄기 때문에 mock과 무관하다. [`01_quick_start.md §6`](01_quick_start.md) 의 `ENABLE_DEVICE_CONTROL_API=false` 가 그 토글.

action_recognition → DCA → SSS 풀 경로를 노트북에서 보려면 DCA·BE 컨테이너도 노트북에 띄워야 한다:

```powershell
# 1) BE/DCA 로컬 띄우기 (mosquitto, mongo, mysql, redis 포함)
cd C:\path\to\S14P31S302
docker compose up -d mongodb mysql redis mosquitto backend device_control

# 2) 로컬 .env (운영 EC2 .env 사용 못 함)
# backend/.env, edge/device_control_api/.env 각각 만들고 아래 한 줄씩
#   SSS_DEMO_STUB=false
#   BE_DEMO_STUB=false

# 3) action_recognition 노트북 실행 (ENABLE_DEVICE_CONTROL_API=true, BACKEND/DCA URL은 localhost)
cd action_recognition
.\venv\Scripts\activate
python main.py --source video --video-path test_videos\01_baseline.mp4 --video-mode all-frames --log-level INFO
```

DCA → SSS 호출은 **enterprise SSS endpoint** (`SSS_BASE_URL`, 기본 `http://paymentinapp.iptime.org:9000`) 로 나가므로 네트워크 도달 가능해야 한다.

## 4. 실제 흐름 (mock 끈 상태)

1. **action_recognition (노트북)**: 카메라/영상에서 `PLOTTER_EXIT` 이벤트 발행 → DCA `POST /scan-queue` 호출
2. **DCA**: `goto_sec` → `snap` → SSS `/analyze/overview` HTTP 호출 (real)
3. **SSS**: 박스 감지·바코드 OCR → `AnalysisResponse` 반환 (real `detected_item_count`, items[])
4. **DCA**: `next_action` 분기 (`SECTION_FINISH` / `MOVE_*` / `analyze_retry`)
5. **BE**: `POST /internal/scan/result` 수신 → `process_scan_result` → `_map_sku` (real SKU 매핑) → batches reconcile
6. **BE**: `asyncio.create_task(check_stock_alerts)` → 알림 잡 → Change Stream → socket.io
7. **FE**: 알림 카드·SKU 상세·Last Scan Information 자동 갱신 (real scan_sessions)

## 5. Mock 켰을 때와 다른 점

| 항목 | Mock ON (default) | Mock OFF (real) |
|---|---|---|
| SSS HTTP 호출 | 안 함 (stub 즉시 반환) | enterprise SSS로 multipart POST |
| `detected_item_count` | 4·3 무한 토글 | SSS의 실측 감지 수 (가변) |
| `next_action` | `SECTION_FINISH` 고정 | SSS 판단 (`MOVE_*`, `analyze_retry` 등 가능) |
| `_map_sku` | section 1~4 → 강제 SKU | real barcode/OCR 결과 기반 |
| Last Scan (section 1·2) | "방금 스캔됨" 강제 토글 | scan_sessions의 실제 finished_at |
| 박스 보충/제거 효과 | 무한반복 4↔3 | 실제 변화 반영 (4→3→2→4) |

## 6. 트러블슈팅

### SSS 응답 timeout

```text
httpx.ReadTimeout: ...
```

확인:
- `SSS_BASE_URL` 도달 가능 여부 (운영 endpoint는 사설망 + IP 화이트리스트 가능성)
- DCA `_HTTP_TIMEOUT = 60.0` 충분한지

### detected_item_count 가 항상 0

확인:
- 카메라 노출/포커스 ([`06_calibration_guide.md`](06_calibration_guide.md) 참조)
- SSS barcode 인식 정확도 (SKU 라벨이 화면에 잘 잡히는지)
- DCA가 진짜 `/analyze/overview` 호출했는지: `sudo docker logs device_control | grep analyze`

### `_map_sku` 가 임시 SKU 자동 생성 (`auto_created_sku`)

real SSS가 barcode를 반환하지만 BE의 `skus` 테이블에 등록되지 않은 경우.
BE 로그:

```text
[internal_service] sku auto-created: tmp-XXXXXXXXXXXX
```

대응:
- `skus` 테이블에 정식 SKU 등록 (운영자 작업)
- 또는 BE_DEMO_STUB=true로 일시 회귀 (section_id 강제 매핑이 카버)

### Last Scan Information 옛 시각 표시

mock 꺼진 상태에서 section 1·2의 last_scan_at이 옛 시각이면, scan_sessions가 실제로 새로 생성 안 됨.
→ DCA `process_scan_result` 가 BE까지 안 닿았음 (네트워크/timeout/auth 확인).

## 7. 다시 mock 켜기 (시연 환경 복구)

```bash
sudo sed -i 's/SSS_DEMO_STUB=false/SSS_DEMO_STUB=true/' /home/ubuntu/app/.env.dca
sudo sed -i 's/BE_DEMO_STUB=false/BE_DEMO_STUB=true/' /home/ubuntu/app/.env
sudo docker compose restart backend device_control
```

또는 해당 라인 삭제 (기본값이 `true` 라 미지정 시 자동 ON).

## 관련 문서

- [`01_quick_start.md`](01_quick_start.md) — action_recognition 단독 실행
- [`03_command_guide.md`](03_command_guide.md) — main.py 옵션
- [`06_calibration_guide.md`](06_calibration_guide.md) — calibration sync
- [`../../docs/api/sss/external_api.md`](../../docs/api/sss/external_api.md) — SSS HTTP 컨트랙트
