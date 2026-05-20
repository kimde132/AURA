# docs/plan

협의 중이거나 합의 대기 중인 작업 plan을 보관하는 폴더.

## 흐름

1. 새 작업·정합 이슈가 발생하면 협의안 `.md`를 작성한다.
2. 합의·결정 후 구현으로 진행되며, 의미가 큰 결정은 `docs/adr/`로 승격한다.
3. **구현 완료 또는 효력 상실 시 plan 파일은 삭제** (이력은 git history 또는 승격된 ADR로 보존). 본 폴더는 *현재 진행/대기 중인 작업*만 유지.

## 현재 plan (2026-05-21 기준)

| 파일 | 상태 | 비고 |
|---|---|---|
| [`section_mappings_invalidation_webhook.md`](section_mappings_invalidation_webhook.md) | 보류 | 모든 통합 기능 안정화 후 진행 (사용자 결정) |
| [`z_motor_temp_clamp.md`](z_motor_temp_clamp.md) | **임시 적용 중** | Z 모터 고장 보호. move_z를 +z 1mm로 강제. 부품 복구 후 원복 + 본 plan 삭제 |
| [`mysql_utf8mb4_reseed_runbook.md`](mysql_utf8mb4_reseed_runbook.md) | 운영 적용 완료 | 한글 mojibake 복구 절차. 향후 재발 방지·신규 EC2 배포 시 참조 |

> 직전 완료 (2026-05-20 ~ 21):
> - `basemodel_response_migration.md` (0~4차, 69 endpoint 변환)
> - `erd_followup_cleanup.md` (F1/F7 — skus 물리치수 제거·scan_id int 통일)
> - `dca_magic_numbers_to_env.md` (DCA sleep·정책 상수 6종 `.env` 외부화)
> - `integration_flow_audit.md` (BE↔DCA↔AI↔FE 7 flow 정합. BE/AI fix 적용 완료, FE 협의 회신 송부)

## 파일 네이밍

도메인 기반 snake_case. 예: `scan_image_upload_dca.md`, `sss_contract_alignment.md`.

## 주의

- 한 plan = 한 협의 주제. 범위가 커지면 별도 plan으로 분리.
- 관련 plan·ADR·코드와는 cross-link로 정합성을 유지.
- 구현 완료 plan은 *삭제*가 정합 — 이중 진실 소스(plan + ADR/code) 방지.
- README.md는 삭제하지 않음.
