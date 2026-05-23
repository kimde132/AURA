# E2E Tests — Playwright + pytest-playwright

> AURA 시연 흐름 회귀 테스트. Selenium 대체.
> 시연 시나리오 [`docs/demo/demo_scenario_v2.md`](../docs/demo/demo_scenario_v2.md) 와 같은 흐름을 자동화로 검증.

## 셋업

```powershell
# Windows
cd e2e
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium       # 브라우저 binary
```

```bash
# Linux/macOS
cd e2e
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## 실행

```bash
# 전체
pytest

# smoke만 (빠른 정상경로)
pytest -m smoke

# headed 모드 (화면 띄우기)
pytest --headed

# 다른 환경 (로컬 docker-compose)
pytest --base-url=http://localhost
# 또는 .env에 E2E_BASE_URL=...
```

## 디렉토리

```
e2e/
├── README.md           (본 파일)
├── requirements.txt    Python 의존성
├── pytest.ini          pytest 설정 + 기본 base-url + screenshot/video 정책
├── conftest.py         fixtures (logged_in_page, base_url, authenticated_context)
├── .env.example        E2E_BASE_URL / E2E_ADMIN_USER / E2E_ADMIN_PASS
└── tests/
    ├── test_01_login.py                       # 로그인 정상/실패
    ├── test_02_inventory_adjust_alert.py      # 재고 조정 → 알림 자동 등장
    ├── test_03_inbound_alert_close.py         # 입고 → 알림 auto-close
    ├── test_04_validity_filter.py             # 유통기한 chip + 필터
    └── test_05_last_scan_section.py           # Last Scan KST + cycle 토글
```

## 사전조건

- BE/FE 운영 환경(`https://k14s302.p.ssafy.io`)이 정상 가동 중
- mock 환경 (`SSS_DEMO_STUB=true`, `BE_DEMO_STUB=true`) 또는 mock-off 어느 쪽이든 동작
- 시연 SKU 4개가 시드되어 있음 (특히 `tmp-20763000001136` 타이레놀)
- test_03 실행 전 stock low 알림이 있다고 가정 (test_02 이후 또는 admin trigger-stock 호출)

## 알려진 한계

- **selector**는 placeholder. FE에 `data-testid` 일관 부여 시 selector 강화 필요. 현재는 text content 또는 input type 기반으로 best-effort 매칭.
- **async polling 지연**: 알림 잡(`check_stock_alerts`) 폴링 주기 ~10s. test_03 등 close 검증에는 11s wait + reload 포함.
- **socket.io 실시간 검증**은 별도 권장 — 현재 테스트는 reload 기반 확인.
- mock cycle은 `_DEMO_CALL_COUNT` 가 DCA·BE 둘 다 in-memory라 컨테이너 재시작 시 초기화. 시퀀스 의존 테스트(test_05_toggles)는 컨테이너 fresh 가정.

## Jenkins integration (TODO)

```groovy
stage('E2E') {
    when { branch 'master' }
    steps {
        sh 'cd e2e && python -m venv venv && . venv/bin/activate && pip install -r requirements.txt && playwright install chromium && pytest -m smoke'
    }
    post {
        always {
            archiveArtifacts 'e2e/test-results/**'
        }
    }
}
```

처음에는 smoke만 실행 + 실패해도 빌드 통과 (`|| true`) 단계로 시작 → 안정화 후 strict.

## 트러블슈팅

| 증상 | 대응 |
|---|---|
| `playwright install` 실패 | 방화벽 / 프록시 환경에서 `PLAYWRIGHT_BROWSERS_PATH` 또는 `--with-deps` 사용 |
| timeout in `wait_for_url` | base-url 도달성 확인 (`curl -I {base_url}`) |
| selector not found | FE 코드 변경 가능성. test 파일의 placeholder selector 갱신 |
| screenshot 안 남음 | `pytest.ini`의 `--screenshot=only-on-failure` 확인 |

## 관련 문서

- [`docs/demo/demo_scenario_v2.md`](../docs/demo/demo_scenario_v2.md) — v2 시연 흐름 (E2E와 같은 step)
- [`exec/demo_scenario.md`](../exec/demo_scenario.md) — 평가관용 흐름
- [Playwright Python docs](https://playwright.dev/python/)
