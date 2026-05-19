# docs/plan

협의 중이거나 합의 대기 중인 작업 plan을 보관하는 폴더.

## 흐름

1. 새 작업·정합 이슈가 발생하면 협의안 `.md`를 작성한다.
2. 합의·결정 후 구현으로 진행되며, 의미가 큰 결정은 `docs/adr/`로 승격한다.
3. plan 자체는 협의 이력으로 보존하거나, 효력을 잃으면 삭제한다.

## 파일 네이밍

도메인 기반 snake_case. 예:
- `scan_image_upload_dca.md`
- `sss_contract_alignment.md`
- `section_mappings_invalidation_webhook.md`
- `scan_queue_retry_branch_alignment.md`

## 주의

- 한 plan = 한 협의 주제. 범위가 커지면 별도 plan으로 분리.
- 관련 plan·ADR·코드와는 cross-link로 정합성을 유지.
- README.md는 삭제하지 않음.
