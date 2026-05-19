# API 문서 인덱스

AURA 시스템에서 컴포넌트 간 통신 규약을 정리한 폴더다. 각 폴더는 도메인 단위로 분리되어 있고, 정본 문서는 폴더 안의 도메인 명 `.md`다.

## 디렉토리 구조

```
docs/api/
├── README.md                     ← 본 문서 (인덱스)
├── system_conventions.md         공통 기반 — 용어/식별자 체계/공간 계층/통신 흐름
├── dca/
│   └── http_api.md               DCA가 외부에 노출하는 HTTP API (호출자별 섹션)
├── mqtt/
│   └── protocol.md               DCA ↔ Jetson MQTT 통신 규약
├── sss/
│   ├── external_api.md           외부 기업 분석 서버(SSS) HTTP API
│   └── samples/                  SSS 응답 샘플 JSON 3종
└── legacy/
    ├── README.md                 legacy 문서 안내
    └── enterprise_integration_spec.md  (외부 참조용, 정본 아님)
```

## 문서 한 줄 요약

| 문서 | 다루는 범위 | 호출자/주체 |
|---|---|---|
| [`dca/http_api.md`](dca/http_api.md) | DCA HTTP 엔드포인트 (이동·촬영·인원감지·스캔큐·sections CRUD·헬스) | SSS / AI 서버 / Jetson / BE·관리자 |
| [`mqtt/protocol.md`](mqtt/protocol.md) | DCA ↔ Jetson MQTT 토픽·액션·시퀀스·z축 정책 | DCA(pub) ↔ Jetson(sub/resp) |
| [`sss/external_api.md`](sss/external_api.md) | SSS `/analyze/overview`, `/analyze/retry` 컨트랙트 + next_action 분기 | DCA → SSS |
| [`system_conventions.md`](system_conventions.md) | 시스템 전체 용어·식별자·공간 계층 | 전체 팀 |
| [`legacy/README.md`](legacy/README.md) | 더 이상 정본 아님. 참조 시 주의 | — |

## 상황별 어디를 봐야 하나

- **"DCA가 어떤 HTTP API를 받나"** → [`dca/http_api.md`](dca/http_api.md)
- **"Jetson에 어떤 MQTT 명령을 보내나"** → [`mqtt/protocol.md`](mqtt/protocol.md)
- **"분석 서버(SSS)에 어떻게 요청하나, 응답은 어떻게 생겼나"** → [`sss/external_api.md`](sss/external_api.md)
- **"section_id·plotter_id 같은 식별자 명명 규칙"** → [`system_conventions.md`](system_conventions.md), 각 도메인 문서의 "명명 규칙" 섹션
- **"왜 이렇게 설계했나"** → `docs/adr/` (ADR-022/027/029/030/031/032/033/034/039/047 등)

## 작성 컨벤션

모든 도메인 문서는 다음 섹션을 갖는다.

1. 메타 — Base URL/Broker, 호출자, 인증, 통신 규약, 엔드포인트(또는 액션) 목록
2. 엔드포인트별 상세 — Request 표, Response 표, 샘플
3. 운용 시나리오 — 시퀀스 다이어그램
4. 정합성 메모 — 타입 변환, echo 규약, SSoT 등 외부에서 알기 어려운 약속
5. 변경 이력

응답 샘플이 풍부한 경우 별도 `samples/` 폴더로 분리 (현재 `sss/samples/`만 해당).
