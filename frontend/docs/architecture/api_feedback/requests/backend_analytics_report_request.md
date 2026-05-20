# Backend 협의 요청 — 07 Operational Stats 리포트의 "AI 원인분석" endpoint (Post-MVP 신규 기능)

> **부담 드리려는 게 아닙니다.** Frontend 가 **리포트 본문·예측까지 단독으로 완결**해서 데모합니다. 본 요청 = 그 위에 *선택적으로* 얹는 **"AI 원인분석 단락" 하나**를 LLM 으로 생성하기 위한 **endpoint 1개 + `.env` 키 1줄** 추가 요청입니다. backend 가 못/안 해도 리포트는 1~4번 블록(수치·예측)으로 멀쩡히 동작합니다(섹션만 빠짐).
>
> 작성: Frontend (BK) · 2026-05-20

---

## 0. TL;DR — backend 가 할 일

| 항목 | 범위 |
|---|---|
| 신설 endpoint | **`POST /analytics/report`** 1개 |
| `.env` 키 | `LLM_API_KEY` (+ `LLM_MODEL`) 1줄 |
| LLM SDK 호출 | provider SDK 1개 (Gemini/OpenAI/Claude 등 택1) |
| **신규 DB·쿼리·모델** | **0** — 입력 데이터를 프론트가 다 보냄 |
| 인가 | 기존 JWT (`ops_manager`) 가드 재사용 |
| 코드량 | endpoint handler ~수십 줄 (입력 검증 + 프롬프트 조립 + SDK 호출 + 응답 변환) |

→ "이 부분에 이것만 추가해 주세요" 가 성립하도록 입력/출력 스키마와 프롬프트 출발안을 아래에 박았습니다.

---

## 1. 배경

- 07 Operational Stats 의 리포트/예측 기능은 `page_layout_outline §07` 에서 "`POST /reports` 없음" 사유로 **Post-MVP 이연**되었던 항목.
- 이번에 frontend 가 자급 가능한 부분(정형 리포트 + 결정형 예측)을 끌어와 **단독으로 구현**. 본 요청 = 거기에 **"AI 원인분석" 자연어 단락**만 LLM 으로 추가하는 마지막 1조각.
- 기획 의도 매핑: 초기 서비스 소개 #4 *"소비 패턴 시계열 분석 기반 재고 부족 예측 및 원인 분석"* 중 **'원인 분석'** 부분을 본 endpoint 가 담당. **예측 숫자는 프론트가 결정형 수식으로 자체 산출**(LLM 에 숫자 시키지 않음 — 환각 방지).

---

## 2. 책임 분리 (반드시 — 운영 안전)

| 영역 | 담당 | 이유 |
|---|---|---|
| 수치·예측 숫자(부족 일수·소비율 등) | **frontend deterministic** (선형회귀·이동평균) | 설명가능·재현가능·신뢰성 |
| 자연어 원인분석 단락 | **본 endpoint(LLM)** | 서술·뉘앙스 |

LLM 은 우리가 *이미 계산해 보낸 숫자·맥락*을 입력받아 *문장으로 해설*만 합니다.

---

## 3. 제안 endpoint contract

### Request

```
POST /api/v1/analytics/report
Authorization: Bearer <JWT>      (기존 ops_manager 권한 가드 재사용)
Content-Type: application/json

{
  "lang": "ko",                  // "ko" | "en"
  "period": { "from": "2026-05-01", "to": "2026-05-20" },
  "summary": {
    "kpi": {
      "inbound_total": 1240,
      "outbound_total": 980,
      "shortage_count": 7,
      "fefo_violations": 2,
      "vs_prev_inbound_pct": 12.3,
      "vs_prev_outbound_pct": -3.1
    },
    "shortage_top": [
      { "sku_id": "sku-001", "display_name": "Product A", "current_qty": 12, "standard_qty": 40, "shortage_qty": 28, "status": "critical" },
      { "sku_id": "sku-007", "display_name": "Product G", "current_qty": 5,  "standard_qty": 20, "shortage_qty": 15, "status": "critical" }
    ],
    "fefo_violations": [
      { "sku_id": "sku-003", "display_name": "Product C", "violation_type": "picked_later_expiry", "zone_id": "zone-A" }
    ],
    "zone_flow": [
      { "zone_id": "zone-A", "inbound": 420, "outbound": 380 },
      { "zone_id": "zone-B", "inbound": 510, "outbound": 410 }
    ]
  },
  "forecast": [
    { "sku_id": "sku-001", "display_name": "Product A", "current_qty": 12, "daily_consumption": 1.4, "days_to_stockout": 8.5, "r_squared": 0.82 },
    { "sku_id": "sku-007", "display_name": "Product G", "current_qty": 5,  "daily_consumption": 0.6, "days_to_stockout": 8.3, "r_squared": 0.71 }
  ]
}
```

### Response (200)

```
{
  "narrative": "5월 1~20일 기간 동안 출고가 전월 대비 ... (3~6개 단락 자연어)",
  "model": "gemini-1.5-flash",         // 실제 사용 모델 식별자
  "generated_at": "2026-05-20T05:21:43Z",
  "input_tokens": 2840,                // 비용 모니터링 (선택)
  "output_tokens": 612
}
```

### Error 응답 (frontend graceful 처리 — backend 는 status code 만 정확히)

| status | 의미 | frontend 동작 |
|---|---|---|
| 200 | 정상 | "AI 원인분석" 섹션 렌더 |
| 400 | 입력 스키마 오류 | 섹션 숨김 + 콘솔 로그 |
| 401 | 토큰 만료/무효 | 기존 글로벌 401 인터셉터(세션만료 페이지) 발동 |
| 403 | ops_manager 아님 | 섹션 숨김 |
| 429 | 레이트리밋 초과 | 섹션 숨김 + 사용자 안내 토스트 |
| 502 / 504 | LLM 업스트림 오류/타임아웃 | 섹션 숨김 |
| 500 | 기타 | 섹션 숨김 |

error body 는 FastAPI 기본 `{ "detail": "<short reason>" }` 으로 충분.

### Pydantic schema (paste-ready)

```python
from pydantic import BaseModel, Field
from typing import List, Literal, Optional
from datetime import datetime

class Period(BaseModel):
    from_: str = Field(alias="from")            # "YYYY-MM-DD"
    to: str

class KPI(BaseModel):
    inbound_total: int
    outbound_total: int
    shortage_count: int
    fefo_violations: int
    vs_prev_inbound_pct: Optional[float] = None
    vs_prev_outbound_pct: Optional[float] = None

class ShortageItem(BaseModel):
    sku_id: str
    display_name: str
    current_qty: int
    standard_qty: int
    shortage_qty: int
    status: str

class FefoViolation(BaseModel):
    sku_id: str
    display_name: str
    violation_type: str
    zone_id: str

class ZoneFlow(BaseModel):
    zone_id: str
    inbound: int
    outbound: int

class Summary(BaseModel):
    kpi: KPI
    shortage_top: List[ShortageItem] = []
    fefo_violations: List[FefoViolation] = []
    zone_flow: List[ZoneFlow] = []

class ForecastItem(BaseModel):
    sku_id: str
    display_name: str
    current_qty: float
    daily_consumption: float
    days_to_stockout: float
    r_squared: Optional[float] = None

class ReportRequest(BaseModel):
    lang: Literal["ko", "en"] = "ko"
    period: Period
    summary: Summary
    forecast: List[ForecastItem] = []

class ReportResponse(BaseModel):
    narrative: str
    model: str
    generated_at: datetime
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
```

---

## 3.5 프롬프트 (paste 가능 · ko / en)

### system prompt (ko)

```
당신은 물류 창고 운영 데이터 분석가입니다. 운영 매니저가 5분 안에 읽고 의사결정에 활용할 수 있는, 3~6개 단락의 한국어 원인 분석 보고를 작성하세요.

[지켜야 할 규칙]
1. 입력 JSON 의 수치만 인용하세요. 새 숫자를 만들지 마세요.
2. 부족(shortage_top), FEFO 위반(fefo_violations), Zone 간 입출고 편차(zone_flow), 부족 예측(forecast) 결과의 원인을 추정 가능한 범위에서 서술하세요.
3. 단정 금지. 추측·해석에는 "가능성 있음", "추정", "보입니다" 같은 헷지를 명시하세요.
4. 형식: 일반 문단만. 불릿/표/마크다운 헤더 사용 금지.
5. SKU 식별은 display_name 으로 (sku_id 가 본문에 노출되지 않도록).
6. 사후 조치 제안을 1단락 포함하세요 (재고 보충·FEFO 점검·Zone 재배치 등).
7. 출력은 본문만 — "다음은 보고입니다" 같은 메타 문장 금지.
```

### system prompt (en)

```
You are a logistics warehouse operations data analyst. Write a 3-6 paragraph English cause analysis report that an operations manager can read in 5 minutes and use for decisions.

[Rules]
1. Cite only the numbers in the input JSON. Do not invent new numbers.
2. Discuss the likely causes of shortages (shortage_top), FEFO violations (fefo_violations), Zone inbound/outbound imbalances (zone_flow), and stockout forecasts (forecast).
3. Use hedging language ("likely", "possibly", "appears to") for any inference. No definitive claims.
4. Format: plain paragraphs only. No bullets, tables, or markdown headers.
5. Refer to SKUs by display_name (never expose sku_id in the body).
6. Include one paragraph of follow-up recommendations (replenishment, FEFO check, zone rebalancing, etc.).
7. Output the report body only — no meta sentences like "Here is the report".
```

### user message (양 언어 공통)

request body JSON 을 문자열로 그대로 user message 에 전달.

---

## 4. backend 측 구현 범위 (구체)

### 4.1 파일 / 위치 (FastAPI 컨벤션 추정 — 기존 구조에 맞춰 조정)

- `app/api/v1/analytics.py` — 기존 analytics 라우터가 있으면 핸들러만 추가
- `app/schemas/analytics_report.py` — §3 Pydantic 모델 paste
- `app/services/llm_report.py` — 프롬프트 조립 + LLM SDK 호출(이 모듈만 provider 종속)

### 4.2 ENV 변수 (전부 backend `.env`)

| 변수 | 필수 | 기본/예시 | 설명 |
|---|---|---|---|
| `LLM_API_KEY` | ✅ | (BK 가 전달) | provider 발급 키 |
| `LLM_MODEL` | ✅ | (BK 가 전달, 예 `gemini-1.5-flash`) | 호출할 모델 식별자 |
| `LLM_PROVIDER` | 선택 | `gemini` | SDK 분기용(한 provider 만 쓰면 생략) |
| `LLM_TIMEOUT_SECONDS` | 선택 | `25` | SDK 호출 타임아웃 |
| `LLM_MAX_OUTPUT_TOKENS` | 선택 | `1200` | 출력 상한 — 비용·시간 제어 |
| `LLM_REPORT_RATE_LIMIT_PER_HOUR` | 선택 | `30` | user-당 시간당 호출 상한 |

### 4.3 의존성 (provider 1택 — BK 가 결정해 전달)

provider 별 SDK 패키지 (택 1 후 `requirements.txt` 1줄 추가):

- `google-generativeai` (Gemini)
- `openai` (OpenAI)
- `anthropic` (Claude)

### 4.4 캐시 (권장 · 비용 절감)

- 기존 Redis 사용 (`docker-compose.yml` 에 이미 있음)
- key = `report:` + `sha256(canonical_json(payload))`
- TTL = `600`초 (10분)
- 같은 payload 재요청 시 캐시 반환 — 매니저가 빠르게 2번 클릭해도 1회 과금

### 4.5 레이트리밋 (권장)

- 사용자(`user_id`) 당 시간당 `LLM_REPORT_RATE_LIMIT_PER_HOUR` 회 초과 시 `429`.

### 4.6 로깅 / 관측 (권장)

호출당 1줄 로그: `user_id, model, input_tokens, output_tokens, latency_ms, cache_hit`. 토큰 수는 provider SDK 응답의 `usage` 필드 사용.

### 4.7 핸들러 의사코드 (구조 가이드 — 실제는 backend 컨벤션에 맞춤)

```python
# app/api/v1/analytics.py
from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime
from app.schemas.analytics_report import ReportRequest, ReportResponse
from app.services.llm_report import generate_narrative
from app.core.auth import require_role          # 기존 가드 재사용
from app.core.cache import get_redis            # 기존
# ...

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.post("/report", response_model=ReportResponse)
async def report(
    payload: ReportRequest,
    user = Depends(require_role("ops_manager")),
):
    redis = await get_redis()
    cache_key = "report:" + sha256_canonical(payload)

    if cached := await redis.get(cache_key):
        return ReportResponse.model_validate_json(cached)

    if not await rate_limit_ok(user.id):
        raise HTTPException(status_code=429, detail="rate limited")

    try:
        narrative, model_id, usage = await generate_narrative(payload)
    except TimeoutError:
        raise HTTPException(status_code=504, detail="llm timeout")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"llm upstream: {e}")

    resp = ReportResponse(
        narrative=narrative,
        model=model_id,
        generated_at=datetime.utcnow(),
        input_tokens=usage.get("input_tokens"),
        output_tokens=usage.get("output_tokens"),
    )
    await redis.setex(cache_key, 600, resp.model_dump_json())
    return resp
```

`generate_narrative(payload)` = §3.5 프롬프트(`payload.lang` 분기) + payload JSON 을 user message 로 → provider SDK 호출 → `(narrative_str, model_id, usage_dict)` 반환. provider 종속 코드는 이 모듈에만.

### 4.8 curl 검증 (구현 직후 즉시 실행)

```bash
TOKEN=<ops_manager JWT>
curl -X POST https://<host>/api/v1/analytics/report \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "lang": "ko",
    "period": { "from": "2026-05-01", "to": "2026-05-20" },
    "summary": {
      "kpi": { "inbound_total": 1240, "outbound_total": 980, "shortage_count": 7, "fefo_violations": 2 },
      "shortage_top": [{ "sku_id":"sku-001","display_name":"Product A","current_qty":12,"standard_qty":40,"shortage_qty":28,"status":"critical" }],
      "fefo_violations": [],
      "zone_flow": [{ "zone_id":"zone-A","inbound":420,"outbound":380 }]
    },
    "forecast": [{ "sku_id":"sku-001","display_name":"Product A","current_qty":12,"daily_consumption":1.4,"days_to_stockout":8.5,"r_squared":0.82 }]
  }'
```

기대: `200` + `narrative` 3~6단락 한국어 (부족·FEFO·Zone·예측 원인 추정 + 후속 조치 1단락 포함).

### 4.9 구현 체크리스트 (backend 한눈 진행 순서)

- [ ] `requirements.txt` 에 LLM SDK 패키지 1줄 추가
- [ ] `app/schemas/analytics_report.py` 에 §3 Pydantic 모델 paste
- [ ] `app/services/llm_report.py` 에 `generate_narrative()` 구현 (§3.5 프롬프트 lang 분기 + SDK 호출 + usage 추출)
- [ ] `app/api/v1/analytics.py` 에 §4.7 handler paste (라우터 mount 점에 등록)
- [ ] `.env` 에 `LLM_API_KEY` + `LLM_MODEL` 추가 (BK 가 전달한 값)
- [ ] (권장) Redis 캐시·레이트리밋 적용
- [ ] §4.8 curl 로 1회 검증 (200 + 한국어 narrative)
- [ ] 로그 1줄 확인 (model·token 수·latency)

**0 인 것**: 신규 DB 테이블·신규 쿼리·새 분석 로직 — 데이터는 프론트가 다 가공해 보냅니다.

---

## 5. 키 보관 / 보안 (반드시)

- 키는 **backend `.env` 만** — `docker-compose.yml` 이 이미 `/home/ubuntu/app/.env` 를 backend 컨테이너에 마운트하고 있어 **추가 인프라 0**.
- 프론트 빌드 번들 / repo 커밋 / 채팅·이슈 트래커 어디에도 키 X. (frontend Vite env 에 절대 두지 않음 — 빌드 번들에 그대로 박혀 노출됨.)
- 키 발급/전달: PM/팀 승인 → BK 또는 백엔드 담당자가 콘솔에서 발급 → 직접 EC2 `.env` 에 기입(채팅·repo 경유 X).
- **데이터 보존 / PII**: provider 콘솔에서 *"입력 데이터를 모델 학습에 사용하지 않음"* 설정 권장 (Gemini "Data sharing" off / OpenAI "Data controls" → no-train / Anthropic 기본 no-train 정책 확인). 입력은 내부 SKU 식별자·수량 등 운영 데이터라 외부 학습에 흘러가면 안 됨.

---

## 6. 모델/공급자

- 공급자·모델 picking 은 **BK 측에서 구매 시 선택**해서 키와 함께 전달.
- backend 는 `LLM_API_KEY` + `LLM_MODEL` env 만 받아 호출 — 모델 swap 자유롭게 가능하도록 구현 권장(특정 공급자 SDK 하드코딩 X 또는 추상화).

---

## 7. 비용 추정 (자릿수 — 정확 단가는 도입 시점 확인 전제)

리포트 1건 토큰량:
- 입력(프롬프트+요약 JSON): ~2,000–4,000 tok
- 출력(자연어 3~6단락): ~500–1,000 tok
- **합 ~3K–5K tok / 1회**

| 모델 등급 | 1회 | 100회/일 (과한 가정) | 월 (현실 MVP: 수~수십 회/일) |
|---|---|---|---|
| Flash/저가 | 1센트 미만 | 수십 센트~$1 | 사실상 무시 가능 (+ 무료 quota 커버 가능성 큼) |
| 프리미엄 | 수 센트 | 수 달러 | 수십 달러 (대량 시) |

통제 레버 = **온디맨드 버튼(매니저가 명시적으로 "생성" 클릭)** + 최근결과 캐시 + 토큰 상한 + 작은 요약만 송신(raw 이벤트 X). MVP 빈도에선 비이슈, 프로덕션 대량은 PM/팀 예산 결정 사안.

---

## 8. Frontend 측 (이미 준비된 것)

- P1 정형 리포트 + P2 결정형 예측 = **단독 구현 진행 중**(backend 0). 본 endpoint 없어도 리포트는 완결.
- 본 endpoint ship 시 frontend 작업 = `fetchReportNarrative()` 어댑터 + "AI 원인분석" 섹션 렌더(소). UI 골격 변경 0.
- endpoint 4xx/5xx/타임아웃 시 graceful 무시(섹션만 안 그림). 데모/운영 모두 안전.

---

## 9. 우선순위 / 부담

- **낮음 · 데모/마감 비차단** — 리포트는 단독 완결.
- 유료키 도입 = **PM/팀 승인 동반 사안** (비용·보안). backend 는 endpoint 만들기 전 그 승인 확인 후 진행 권장.
- 본 요청 = **"가능하면 해주시고, 어려우면 그대로 두셔도 됩니다"** 가 진심.

---

## 9.1 전달 시 체크리스트 (보안 — 본 문서 send 직전 확인)

> **본 문서엔 키를 적지 않습니다.** 계약(요청문서)과 비밀(키)은 같은 매체에 같이 두지 않는 원칙. 아래 체크로 "잊지 않고 따로 보냈는지"만 보장합니다.

- [ ] 본 요청문서를 backend 담당자에게 전달 (Slack DM / 파일 공유 등)
- [ ] **`LLM_API_KEY` 값은 *별도 보안 채널*** 로 전달 (1Password / encrypted DM / 비밀저장소 — 본 문서·repo·이메일·일반 채팅 ❌)
- [ ] `LLM_MODEL` 값(예: 구매한 모델 식별자) 함께 전달 — 키와 같은 채널 OK
- [ ] PM/팀에 유료키 도입·예산 승인 받은 상태인지 확인
- [ ] 키 발급 콘솔에서 **사용량 알림·예산 상한** 설정 (오용·실수 대비)
- [ ] (backend 적용 후) 키가 `/home/ubuntu/app/.env` 외 어디에도 노출되지 않았는지 1회 확인 (로그/빌드 산출물 grep)

---

## 10. 출처 / 추적

- 초기 서비스 소개 #4 (소비 패턴 시계열 분석 → 부족 예측 + 원인 분석)
- `page_layout_outline §07` — 기존 "Report export = Post-MVP" 결정 (`POST /reports` 부재)
- `pending` Post-MVP / `post_mvp_backlog` 추적 — 등재 예정(BK 결정 시)
- `docker-compose.yml` — backend `.env` 마운트 경로(`/home/ubuntu/app/.env`)
- frontend 구현: 별도 turn 에 P1+P2 진행 후 본 endpoint ship 시 1줄 swap

---

## 11. 정리 — 한 줄

> *"리포트·예측은 저희가 다 만들었습니다. **endpoint 1개 + .env 키 1줄**만 추가해 주시면 그 위에 'AI 원인분석' 한 단락이 붙고, 어려우시면 그대로 두셔도 리포트는 정상입니다."*
