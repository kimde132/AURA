# 스캔 E2E 시퀀스 다이어그램

> **모드 전제**: enterprise 모드 (기업 SSS 주도 루프)  
> DCA URL 전달 후 기업 SSS가 /shot-image, /move, /analyze/overview 역호출로 루프를 주도한다.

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
        Note over DCA: person_count 증가, PLOTTER_ENTER relay 없음
    end

    rect rgb(30, 60, 30)
        Note over AI,DCA: 인원 퇴장 후 큐 실행
        AI->>DCA: POST /event/access {PLOTTER_EXIT}
        DCA->>BE: POST /events/access {ZONE_EXIT} relay
        Note over DCA: person_count=0 → drain_queue()
    end

    rect rgb(60, 30, 30)
        Note over DCA,Jetson: DCA 첫 섹션 이동 (Mosquitto MQTT 경유)
        DCA->>Jetson: MQTT goto_sec {num:"1"}
        Jetson-->>DCA: MQTT {bool:true} 이동 완료
        Note over DCA: asyncio.sleep(5.0) 안정화
    end

    rect rgb(20, 45, 70)
        Note over DCA,SSS: 이후 루프: 기업 SSS 주도 (역호출)

        SSS->>DCA: POST /shot-image
        DCA->>Jetson: MQTT snap {}
        Jetson-->>DCA: MQTT {image_name}
        Jetson->>DCA: POST /internal/snap (JPEG)
        DCA->>Jetson: MQTT z_home {}
        Jetson-->>DCA: MQTT {bool:true}
        Note over DCA: asyncio.sleep(2.0) Z 안정화
        DCA-->>SSS: JPEG 반환

        SSS->>DCA: POST /analyze/overview (image)
        SSS->>SSS: 라벨 감지 + 바코드 판독
        DCA-->>SSS: {next_action, confirmed/pending/retry_items}
    end

    alt SECTION_FINISH
        Note over DCA: confirmed_items SKU별 수량 집계
        DCA->>BE: POST /internal/scan/result {scan_id, section_id, items}
        Note over BE: expiry_date별 batch 갱신<br/>초기스캔 여부 판단<br/>last_scanned_at 업데이트
        BE->>BE: scan_items upsert, batches 갱신, inventory_events INSERT
        Note over BE: MongoDB Change Stream → Socket.io 트리거
        BE->>FE: Socket.io emit inventory_update

    else MOVE_UP_SECTION or MOVE_RIGHT_SECTION (이동 필요)
        SSS->>DCA: POST /move {direction, distance}
        DCA->>Jetson: MQTT goto_xy 또는 move_z (Mosquitto MQTT 경유)
        Jetson-->>DCA: MQTT 완료
        DCA-->>SSS: {success:true}
        Note over SSS: 재촬영 루프 계속

    else RETRY
        SSS->>DCA: POST /shot-image (재촬영)
        DCA->>Jetson: MQTT snap (Mosquitto MQTT 경유)
        Jetson->>DCA: POST /internal/snap (JPEG)
        DCA-->>SSS: JPEG 반환
        SSS->>DCA: POST /analyze/retry {target_item_id}
        DCA-->>SSS: {next_action}
    end

    rect rgb(60, 40, 20)
        Note over DCA,SSS: DCA URL 전달 방법<br/>DCA Swagger: http://k14s302.p.ssafy.io:8001/docs<br/>전달 후 SSS 역호출 루프 활성화
    end
```
