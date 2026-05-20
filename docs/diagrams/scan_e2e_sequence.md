# 스캔 E2E 시퀀스 다이어그램

> **모드 전제**: DCA 주도 루프 (ADR-039)
> DCA가 이미지를 촬영해 SSS·BE 양쪽으로 전달 → SSS가 next_action 반환 → DCA가 next_action에 따라 재촬영 또는 종료.
> SSS는 stateless: 매 호출마다 이미지를 받아 분석만 수행.
>
> **식별자 통일**: `scan_id` / `section_id` / `frame_id` 셋이 SSS·BE 양쪽 호출에 동일 값으로 전송 ([`docs/plan/scan_image_upload_dca.md`](../plan/scan_image_upload_dca.md) §2-4).
> **retry 분기 기준**: `next_action == "RETRY"`는 SSS에 없는 값. 진짜 retry는 응답의 `retry_target_ids` 유무로 판단 ([`docs/plan/scan_queue_retry_branch_alignment.md`](../plan/scan_queue_retry_branch_alignment.md) §3 P1).

```mermaid
sequenceDiagram
    participant AI as AI서버
    participant DCA as DCA(:8001)
    participant Jetson as Jetson+플로터
    participant SSS as 기업SSS(:9000)
    participant BE as 클라우드백엔드
    participant FE as 프론트

    rect rgb(30, 30, 60)
        Note over AI,DCA: 재고 변화 감지
        AI->>DCA: POST /scan-queue {sections:[1]}
        DCA->>BE: POST /internal/scan/state {status:"accepted"}
        BE->>FE: Socket.io scan_state {status:"accepted"}
        AI->>DCA: POST /event/access {PLOTTER_ENTER}
        Note over DCA: person_count 증가
    end

    rect rgb(30, 60, 30)
        Note over AI,DCA: 인원 퇴장 후 큐 실행
        AI->>DCA: POST /event/access {PLOTTER_EXIT}
        DCA->>BE: POST /events/access {ZONE_EXIT} relay
        Note over DCA: person_count=0 → drain_queue()
    end

    rect rgb(60, 30, 30)
        Note over DCA,Jetson: 섹션 이동 (Z=0 확보 후 XY 이동)
        DCA->>BE: POST /internal/scan/state {status:"moving"}
        DCA->>Jetson: MQTT z_home {}
        Jetson-->>DCA: MQTT {bool:true}
        DCA->>Jetson: MQTT goto_sec {num:"1"}
        Note over Jetson: XY 이동만. Z 변화 없음.
        Jetson-->>DCA: MQTT {bool:true} 이동 완료
        Note over DCA: asyncio.sleep(5.0) 안정화
    end

    rect rgb(20, 45, 70)
        Note over DCA,Jetson: 최초 촬영 (overview 높이, frame_id=1)
        DCA->>BE: POST /internal/scan/state {status:"scanning"}
        DCA->>Jetson: MQTT move_z {dir:"+z", dist:30}
        Jetson-->>DCA: MQTT {bool:true}
        DCA->>Jetson: MQTT snap {}
        Jetson->>DCA: POST /internal/snap (JPEG)
        DCA->>Jetson: MQTT z_home {}
        Jetson-->>DCA: MQTT {bool:true}
        Note over DCA: asyncio.sleep(2.0) 안정화
    end

    rect rgb(40, 40, 60)
        Note over DCA,SSS: 분석 루프 — SSS 응답(next_action + retry_target_ids) 기반
        loop next_action ≠ SECTION_FINISH (and ≠ null/empty)
            DCA->>BE: POST /internal/scan/state {status:"analyzing"}

            par BE 업로드 (fire-and-forget) — frame_id, section_id 포함
                DCA->>BE: POST /internal/scan/{scan_id}/image (multipart)
                Note over BE: S3 PUT scan-images/{scan_id}/section{section_id}/frame{frame_id}_*.jpg<br/>+ image_assets INSERT
            and SSS 호출 (동기 — next_action 필요)
                alt retry_target_ids 비어있음 (첫 호출 또는 이전 retry 종료)
                    DCA->>SSS: POST /analyze/overview (image, scan_id, section_id, frame_id)
                    SSS-->>DCA: next_action, retry_target_ids, items
                else retry_target_ids 있음 (재시도 진행)
                    loop retry_target_ids 순회 (MAX_RETRY=3, target_id별)
                        DCA->>SSS: POST /analyze/retry (same image, target_item_id, retry_count)
                        SSS-->>DCA: next_action, item (재판독 결과)
                        alt 재판독 성공 또는 SECTION_FINISH
                            Note over DCA: 해당 target_id 종료, 다음 target_id로
                        else MAX_RETRY 도달
                            Note over DCA: UNKNOWN 확정, 다음 target_id로
                        end
                    end
                end
            end

            alt next_action == SECTION_FINISH
                Note over DCA: 루프 종료
            else MOVE_FRONT / MOVE_BACK (Z축 조정 후 재촬영, frame_id++)
                DCA->>Jetson: MQTT move_z {dir, dist:next_action_mm}
                Jetson-->>DCA: MQTT {bool:true}
                DCA->>Jetson: MQTT snap {}
                Jetson->>DCA: POST /internal/snap (JPEG)
                DCA->>Jetson: MQTT z_home {}
                Jetson-->>DCA: MQTT {bool:true}
                Note over DCA: 새 image_data + frame_id++로 다음 loop
            else MOVE_LEFT/RIGHT/UP/DOWN / NEXT_AREA / MOVE_*_SECTION (XY 이동 후 재촬영, frame_id++)
                DCA->>Jetson: MQTT move {direction, dist:next_action_mm}
                Jetson-->>DCA: MQTT {bool:true}
                Note over DCA: asyncio.sleep(5.0) 안정화
                DCA->>Jetson: MQTT move_z {dir:"+z", dist:30}
                Jetson-->>DCA: MQTT {bool:true}
                DCA->>Jetson: MQTT snap {}
                Jetson->>DCA: POST /internal/snap (JPEG)
                DCA->>Jetson: MQTT z_home {}
                Jetson-->>DCA: MQTT {bool:true}
                Note over DCA: 새 image_data + frame_id++로 다음 loop
            else next_action_mm == 0 with MOVE_* (SSS 응답 이상)
                Note over DCA: 강제 종료 + scan_state error<br/>"next_action_mm=0 with {next_action}"
            end
        end
    end

    rect rgb(20, 55, 40)
        Note over DCA,FE: 스캔 결과 저장 및 실시간 반영
        DCA->>BE: POST /internal/scan/result {scan_id, section_id, items}
        Note over BE: expiry_date별 batch 갱신<br/>초기스캔 여부 판단<br/>last_scanned_at 업데이트
        BE->>BE: scan_items upsert, batches 갱신, inventory_events INSERT
        DCA->>BE: POST /internal/scan/state {status:"finished"}
        Note over BE: MongoDB Change Stream → Socket.io 트리거
        BE->>FE: Socket.io emit inventory_update + scan_state {status:"finished"}
    end
```

## 변경 이력

| 날짜 | 변경 내용 |
|---|---|
| 초기 작성 | DCA 주도 루프 시퀀스 |
| 2026-05-19 | 갱신: (1) RETRY 분기 재정의 — `next_action == "RETRY"`는 SSS에 없는 죽은 값, 진짜 retry는 응답의 `retry_target_ids` 유무로 판단. (2) DCA → BE 이미지 업로드 fire-and-forget 추가. (3) scan_state push 단계별 표시(ADR-039). (4) `next_action_mm == 0 with MOVE_*` 예외 종료 분기 추가. (5) 식별자(scan_id/section_id/frame_id) SSS·BE 동일 전송 Note 추가. 근거: [`scan_image_upload_dca.md`](../plan/scan_image_upload_dca.md), [`scan_queue_retry_branch_alignment.md`](../plan/scan_queue_retry_branch_alignment.md). |
