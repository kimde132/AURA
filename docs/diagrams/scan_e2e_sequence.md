# 스캔 E2E 시퀀스 다이어그램

> **모드 전제**: DCA 주도 루프 (ADR-039)  
> DCA가 snap/analyze/overview를 직접 호출하고 next_action에 따라 이동·재시도를 처리한다.  
> 기업 SSS(paymentinapp.iptime.org:9000)는 이미지 분석 + next_action 반환만 담당.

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
        Note over DCA,Jetson: DCA 섹션 이동 (goto_sec 전 Z=0 확보)
        DCA->>Jetson: MQTT z_home {}
        Jetson-->>DCA: MQTT {bool:true}
        DCA->>Jetson: MQTT goto_sec {num:"1"}
        Note over Jetson: XY 이동만. Z 변화 없음.
        Jetson-->>DCA: MQTT {bool:true} 이동 완료
        Note over DCA: asyncio.sleep(5.0) 안정화
    end

    rect rgb(20, 45, 70)
        Note over DCA,Jetson: overview 높이 복원 → snap 1회
        DCA->>Jetson: MQTT move_z {dir:"+z", dist:30}
        Jetson-->>DCA: MQTT {bool:true}
        DCA->>Jetson: MQTT snap {}
        Jetson->>DCA: POST /internal/snap (JPEG)
        DCA->>Jetson: MQTT z_home {}
        Jetson-->>DCA: MQTT {bool:true}
        Note over DCA: asyncio.sleep(2.0) 안정화
    end

    rect rgb(40, 40, 60)
        Note over DCA,SSS: analyze/overview → next_action 루프
        DCA->>SSS: POST /analyze/overview (image)
        SSS-->>DCA: {next_action, confirmed/pending/retry_items}
    end

    alt SECTION_FINISH
        Note over DCA: confirmed_items SKU별 수량 집계
        DCA->>BE: POST /internal/scan/result {scan_id, section_id, items}
        Note over BE: expiry_date별 batch 갱신<br/>초기스캔 여부 판단<br/>last_scanned_at 업데이트
        BE->>BE: scan_items upsert, batches 갱신, inventory_events INSERT
        Note over BE: MongoDB Change Stream → Socket.io 트리거
        BE->>FE: Socket.io emit inventory_update

    else MOVE_FRONT / MOVE_BACK (Z축 이동)
        Note over DCA: execute_analyze_overview 내부에서 move_z 처리
        DCA->>Jetson: MQTT move_z
        Jetson-->>DCA: MQTT {bool:true}
        DCA->>Jetson: MQTT snap {} (재촬영)
        Jetson->>DCA: POST /internal/snap (JPEG)
        DCA->>SSS: POST /analyze/overview (새 이미지)
        SSS-->>DCA: {next_action}

    else MOVE_UP_SECTION / MOVE_RIGHT_SECTION (XY 이동, Z=0 상태로 안전 이동)
        DCA->>Jetson: MQTT move {direction, dist_mm}
        Jetson-->>DCA: MQTT {bool:true}
        Note over DCA: asyncio.sleep(5.0) 안정화
        DCA->>Jetson: MQTT move_z {dir:"+z", dist:30}
        Jetson-->>DCA: MQTT {bool:true}
        DCA->>Jetson: MQTT snap {} (재촬영)
        Jetson->>DCA: POST /internal/snap (JPEG)
        DCA->>Jetson: MQTT z_home {}
        Jetson-->>DCA: MQTT {bool:true}
        DCA->>SSS: POST /analyze/overview (새 이미지)
        SSS-->>DCA: {next_action}

    else RETRY (기존 이미지 재사용, snap 없음)
        loop retry_target_ids 순회
            DCA->>SSS: POST /analyze/retry {target_item_id, retry_count} (기존 JPEG)
            SSS-->>DCA: {next_action}
        end
        Note over DCA: SECTION_FINISH 또는 MAX_RETRY → 종료
    end
```
