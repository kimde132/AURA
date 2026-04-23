# 피그마 우측 주석 페이지별 간단본

- 이 문서는 `데이터 요구사항 정의서` 8장 구조를 그대로 따라가되, 피그마 우측 주석에 바로 붙일 수 있도록 짧은 문안으로 정리한 버전이다.
- 각 항목은 `무엇을 보여주는지`, `필요 데이터`, `계산식/표시 규칙` 중심으로만 적는다.

---

## 8.1.1 메인 대시보드 (Main Dashboard)

### 상단 KPI 요약 카드 (Hero Stats)

```text
[대시보드 KPI 카드]
- 전체 시스템의 현재 재고 정확도, FEFO 준수율, 그리고 유통기한 임박/부족 수량을 요약
- 필요 데이터: 정확도(accuracy_rate), FEFO 준수율(fefo_rate), 임박 건수(expiring_count), 부족 건수(shortage_count)
- 계산식:
  * accuracy_rate: (AI 판독 일치 건수 / 전체 대조 건수) * 100
  * expiring_count: 오늘 기준 D-30일 이내인 SKU 배치 수
- 표시 규칙: 지표별로 전일 대비 증감율(trend_percent) 포함 가능
```

### 금일 운영 현황 (Today's Operations)

```text
[금일 현황 지표]
- 오늘 하루 동안 발생한 작업 활동 및 구역별 부하도 확인
- 필요 데이터: 금일 총 이벤트(today_total_events), 구역별 이벤트 리스트(events_by_zone: [{ zone_id, count, status }])
- 계산식: 오늘 00:00 이후 생성된 EVENT 레코드 집계
- 표시 규칙: 구역별 상태(status)는 'ACTIVE', 'IDLE', 'WARNING' 등으로 구분
```

### 최근 이벤트 분석 (Recent Analysis)

```text
[최근 이벤트 분석 리스트]
- AI가 판독한 최신 재고 변동 내역과 전/후 사진 비교
- 필요 데이터: 이벤트 ID(id), 구역(zone_name), 유형(type), 전/후 이미지(before_img, after_img), 변동 수량(qty_diff), 시간(timestamp)
- 데이터 형태: [{ id, zoneName, type, beforeImg, afterImg, qtyDiff, timestamp }]
- 표시 규칙: 가장 최근 발생한 3~5건 위주로 노출
```

---

## 8.1.2 구역 상세 모니터링 (Zone Detail Monitoring)

### 실시간 카메라 스트림 (Live Feeds)

```text
[구역 카메라 스트림 정보]
- 특정 구역의 RGB 카메라 및 플로터 장착 OAK-D 카메라 접속 정보
- 필요 데이터: 구역 ID(zone_id), 스트림 리스트(feeds: [{ type: 'RGB'|'PLOTTER', stream_url, status }])
- 표시 규칙: status=OFFLINE일 경우 대체 이미지(Placeholder) 표시 경로 제공
```

### 구역 전용 작업 대기열 (Zone Task Queue)

```text
[구역 전용 큐]
- 해당 구역에서 수행 중이거나 대기 중인 로봇/작업자 태스크 리스트
- 필요 데이터: 태스크 ID(task_id), 섹션(section_name), 작업유형(action_type), 상태(status), 생성시간(created_at)
- 데이터 형태: [{ taskId, sectionName, actionType, status, createdAt }]
- 표시 규칙: 현재 수행 중인(status=IN_PROGRESS) 항목을 최상단에 강조
```

### 엣지 장비 상태 (Hardware Telemetry)

```text
[엣지 디바이스 텔레메트리]
- 구역별 컨트롤러(RPi 등) 및 센서의 실시간 하드웨어 상태
- 필요 데이터: 온도(cpu_temp), CPU 부하(cpu_usage), 현재 프레임(fps), 센서 연결 상태(sensors: [{ name, is_connected }])
- 계산식: 하드웨어 센서에서 수집된 원천 데이터(Raw Data)
- 표시 규칙: 온도가 70도 이상이면 위험(warning=true) 플래그 포함
```

---

## 8.2 통합 재고 관리 (Integrated Inventory Management)

### 상단 재고 요약 (Inventory Summary)

```text
[재고 현황 요약]
- 창고 전체의 품목 종류(SKU), 총 수량, 안전 재고 미달 수량을 요약
- 필요 데이터: 총 품목 수(total_sku_count), 총 재고 수량(total_inventory_qty), 안전 재고 미달 건수(under_stock_count)
- 계산식:
  * total_sku_count: COUNT(SKU)
  * under_stock_count: COUNT(INVENTORY) WHERE current_qty < safe_qty
- 표시 규칙: 미달 건수가 1건이라도 있으면 텍스트 색상을 'error'로 강조
```

### 구역별 재고 분포 차트 (Inventory Distribution)

```text
[구역별 재고 분포]
- 창고 구역별 재고 보유량의 비중을 보여주는 도넛/파이 차트
- 필요 데이터: 구역별 통계 리스트(distribution: [{ zone_name, total_qty, percentage }])
- 계산식: `(해당 구역 총 수량 / 전체 재고 수량) * 100`
- 데이터 형태: [{ zoneName, totalQty, percentage }]
```

### 상세 재고 리스트 테이블 (Inventory Table)

```text
[재고 상세 목록]
- SKU별 상세 위치, 수량, 상태 정보를 포함하는 리스트
- 필요 데이터: SKU ID(sku_id), 품목명(name), 구역(zone_id), 섹션(section_id), 현재 수량(current_qty), 안전 수량(safe_qty), 상태(status)
- 데이터 형태: [{ skuId, name, location: { zone, section }, currentQty, safeQty, status }]
- 표시 규칙: current_qty < safe_qty 일 경우 status='LOW_STOCK'으로 표시하고 행 전체 강조
```

### 재고 수정/조정 팝업 (Inventory Adjustment)

```text
[재고 수량 조정]
- 실사와 장부가 다를 경우 수동으로 수량을 조정하는 기능
- 필요 데이터: 대상 SKU ID(sku_id), 현재 수량(current_qty), 조정 후 수량(target_qty), 조정 사유(reason)
- 처리 규칙: POST 요청 성공 시 리스트 즉시 새로고침(Refetch)
```

---

## 8.3 유통기한 추적 및 FEFO (Expiry Tracking & FEFO)

### FEFO 준수율 지표 (FEFO Rate)

```text
[FEFO 준수율 카드]
- 선입선출(First-Expired-First-Out) 원칙이 얼마나 잘 지켜지고 있는지 시각화
- 필요 데이터: FEFO 준수율(fefo_rate), 전일 대비 변동폭(trend_diff)
- 계산식: `(실제 FEFO 준수 출고 건수 / 전체 출고 건수) * 100`
- 표시 규칙: 95% 미만일 경우 경고 색상 적용
```

### 만료 임박 Top 3 (Expiring Soon)

```text
[만료 임박 요약]
- 유통기한이 가장 적게 남은 상위 3개 품목 요약 정보
- 필요 데이터: 임박 리스트(top_expiring: [{ sku_id, name, expiry_date, d_day, status }])
- 계산식: `expiry_date` 기준 오름차순 정렬 후 상위 3건
- 표시 규칙: D-day가 10일 이내면 'critical', 30일 이내면 'warning' 상태 부여
```

### 유통기한 통합 상세 목록 (Unified Expiry Table)

```text
[통합 상세 리스트]
- 모든 유통기한 관리 품목의 상세 정보와 AI 판독 신뢰도 확인
- 필요 데이터: SKU 정보(sku, name), 유통기한(expiry_date), OCR 신뢰도(confidence), 상태(status)
- 데이터 형태: [{ sku, name, expiryDate, confidence, status }]
- 필터 규칙: 전체(ALL), 만료임박(EXPIRING), 검토대기(PENDING) 필터링 지원
- 표시 규칙: confidence < 80% 인 항목은 status='PENDING'으로 표시하여 수동 확인 유도
```

### 판독값 수동 수정 (Expiry Correction)

```text
[유통기한 수동 수정]
- AI가 잘못 판독한 유통기한 날짜를 관리자가 직접 수정
- 필요 데이터: 대상 배정 ID(expiry_id), 변경할 날짜(new_expiry_date)
- 처리 규칙: 수정 완료 시 해당 항목의 status를 'NORMAL'로 변경하고 신뢰도를 100%로 갱신
```

---

## 8.4 작업자 모션 분석 (Worker Motion Analysis)

### 상단 Hero Cards

```text
[모션 Hero Cards]
- 작업자 상호작용량, 이상행동, 평균 체류시간, 무단 접근을 요약하는 카드 묶음
- 필요 데이터: 상호작용 건수(shelf_interaction_count), 이상행동 건수(anomaly_count), 평균 체류시간(avg_dwell_time_ms), 무단 접근 건수(unauthorized_access_count)
- 계산식: 선택 기간·구역 기준 count 및 평균 집계
- 표시 규칙: 미구현이면 enabled=false, 값은 0 또는 "-"
```

### 중단 좌측 실시간 포즈 뷰어

```text
[실시간 포즈 뷰어]
- 작업자 스냅샷 위에 포즈와 방향을 오버레이로 보여주는 실시간 뷰어
- 필요 데이터: 촬영 시각(captured_at), 스냅샷(snapshot_url), 사람 박스(person_box), 포즈 좌표(pose_keypoints), 방향 벡터(direction_vector)
- 계산식: 별도 계산값보다 최신 프레임 좌표 표시가 핵심
- 표시 규칙: 포즈 없으면 빈 배열, 미구현이면 enabled=false
```

### 중단 좌측 최근 상호작용 로그

```text
[최근 상호작용 로그]
- 최근 작업자 상호작용을 시간순으로 보여주는 피드
- 필요 데이터: 발생 시각(occurred_at), 구역명(zone_name), 상호작용 유형(interaction_type), 설명 문구(detail_label)
- 계산식: 최신 이벤트 순 정렬
- 빈 상태: 데이터 없으면 []
```

### 중단 우측 이상행동 감지 로그

```text
[이상행동 로그]
- 작업자 이상행동 감지 결과를 시간순으로 보여주는 실시간 피드
- 필요 데이터: 발생 시각(occurred_at), 구역명(zone_name), 이상 유형(anomaly_type), 심각도(severity), 메시지(message)
- 표시 규칙: 최초 로드는 REST, 이후 신규 감지는 WS로 append
- 빈 상태: 미구현이면 enabled=false
```

### 하단 좌측 상호작용 핫스팟

```text
[상호작용 핫스팟]
- 선반별 상호작용 빈도를 색상 강도로 보여주는 히트맵
- 필요 데이터: 구역명(zone_name), 선반명(shelf_label), 상호작용 건수(interaction_count), 정규화 점수(normalized_score)
- 계산식: 선반별 상호작용 이벤트 count 집계 후 상대 score 계산
- 표시 규칙: 미구현이면 enabled=false, 값이 없으면 0
```

### 하단 우측 체류 시간 분포

```text
[체류 시간 분포]
- 작업자 체류시간이 어느 구간에 몰려 있는지 보여주는 히스토그램
- 필요 데이터: 평균 체류시간(mean_dwell_time_ms), 표준편차(stddev_dwell_time_ms), 구간 시작/종료(bucket_from_ms, bucket_to_ms), 구간별 건수(count)
- 계산식: 체류시간을 구간별로 나눠 histogram 집계
- 빈 상태: 데이터 없으면 histogram=[], outliers=[]
```

---

## 8.5.1 종합 운영 통계

### 상단 Hero Cards

```text
[상단 Hero Cards]
- 재고 소진, 유통기한 위험, 재고 부족, 이상행동 현황을 요약해서 보여주는 카드 묶음
- 필요 데이터: 재고 소진 건수(stock_depletion_count), 유통기한 위험 건수(expiration_risk_count), 재고 부족 건수(stock_shortage_count), 이상행동 건수(anomaly_count), 조회 기간 문구(period_label)
- 계산식: 선택 기간 기준 count 집계
- 표시 규칙: 값이 없으면 0, 미구현 항목은 enabled=false 또는 0 처리
```

### 중단 좌측 상세 통계 분석 Bar 차트

```text
[상세 통계 분석 차트]
- 기간별 재고 소진과 재입고 흐름을 비교하는 막대 차트
- 필요 데이터: 기간(label 또는 bucket_start_at), 재고 소진 건수(stock_out_count), 재입고 건수(restock_count)
- 계산식: 기간 단위로 이벤트 count 집계, 필요 시 부족 건수(shortage_count)와 FEFO 위반 건수(fefo_violation_count)를 보조 시리즈로 추가
- 데이터 형태: [{ label, stockOutCount, restockCount }]
```

### 중단 우측 통합 시스템 및 이벤트 알림

```text
[이벤트 알림 피드]
- 시스템, 재고, FEFO, OCR, 이상행동 이벤트를 시간순으로 보여주는 피드
- 필요 데이터: 발생 시각(occurred_at), 카테고리(category), 이벤트 유형(event_type), 심각도(severity), 제목(title), 메시지(message)
- 표시 규칙: 최초 로드는 REST, 이후 신규 알림은 WS로 append, 같은 event_id는 중복 표시하지 않음
- 빈 상태: 데이터 없으면 []
```

### 하단 좌측 구역별 혼잡도

```text
[구역별 혼잡도 히트맵]
- 구역별 접근량을 색상 강도로 보여주는 히트맵
- 필요 데이터: 구역명(zone_name), 접근 건수(access_count), 정규화 점수(normalized_score)
- 계산식: 구역별 접근 이벤트 count 집계 후 상대 비교용 score 계산
- 표시 규칙: 값이 없으면 0 처리
```

### 하단 우측 구역별 이상 징후 분석

```text
[구역별 이상 징후 리스트]
- 구역별 경고/치명 이상 징후 현황을 보여주는 요약 테이블
- 필요 데이터: 구역명(zone_name), 치명 건수(critical_count), 경고 건수(warning_count), 최근 발생 시각(latest_event_at)
- 계산식: 구역 단위 이상행동 이벤트 count 집계
- 표시 규칙: 미구현 단계면 enabled=false, 목록은 빈 배열 처리
```

---

## 8.5.2 KPI 및 효율 분석 대시보드

### 상단 Hero Cards

```text
[KPI Hero Cards]
- 전체 재고 정확도, FEFO 준수율, 예방 절감액, 최종 운영 정확도를 보여주는 KPI 카드 묶음
- 필요 데이터: 전체 재고 정확도(inventory_accuracy_pct), FEFO 준수율(fefo_compliance_pct), 예방 절감액(fefo_prevention_savings_krw), 최종 운영 정확도(final_operational_accuracy_pct)
- 계산식: 정확도 = (일치 건수 / 전체 스캔 건수) * 100, FEFO 준수율 = (선입선출 정상 출고 건수 / 전체 출고 건수) * 100
- 표시 규칙: 전일 대비 증감률은 색상으로 표시, 분모가 0이면 null 처리 후 화면에는 "-"
```

### 중단 메인 KPI 추이 차트

```text
[KPI 추이 차트]
- 기간별 전체 재고 정확도와 FEFO 준수율 변화를 보여주는 선 차트
- 필요 데이터: 기간(label 또는 bucket_start_at), 전체 재고 정확도(inventory_accuracy_pct), FEFO 준수율(fefo_compliance_pct), 최종 운영 정확도(final_operational_accuracy_pct)
- 계산식: 각 기간별 비율 재계산, 필요 시 목표선(target)을 함께 표시
- 데이터 형태: [{ label, inventoryAccuracyPct, fefoCompliancePct, finalOperationalAccuracyPct }]
```

### 하단 좌측 자동화 전/후 재고 소진율 비교

```text
[재고 소진율 비교]
- 자동화 도입 전후 재고 소진율을 구역별로 비교하는 차트
- 필요 데이터: 구역명(zone_name), 도입 전 소진율(before_depletion_rate_pct), 도입 후 소진율(after_depletion_rate_pct)
- 계산식: 소진율 = (소진 건수 / 기준 재고 또는 전체 대상 건수) * 100, 전후 차이는 delta_pct_point로 표시
- 표시 규칙: 분모가 0이면 null, 미구현이면 enabled=false
```

### 하단 우측 자동화 전/후 재고 보충 누락률 비교

```text
[보충 누락률 비교 + 인사이트]
- 자동화 전후 보충 누락률과 개선 해석 문구를 함께 보여주는 영역
- 필요 데이터: 도입 전 누락률(before_miss_rate_pct), 도입 후 누락률(after_miss_rate_pct), 인사이트 문구(insight_summary)
- 계산식: 누락률 = (보충 누락 건수 / 전체 보충 필요 건수) * 100, 개선 폭은 improvement_pct_point
- 표시 규칙: 정책 미확정이면 안내 문구 표시, 미구현이면 enabled=false
```

---

## 8.5.3 AI 및 시스템 성능

### 상단 Telemetry Cards

```text
[Telemetry Cards]
- GPU, 엣지, MQTT, 카메라 노드 상태를 요약해서 보여주는 실시간 카드 묶음
- 필요 데이터: GPU 사용률(util_pct), VRAM 사용량/전체량(vram_used_mb, vram_total_mb), 엣지 CPU 사용률(cpu_util_pct), MQTT 연결 상태(connection_state), 활성 카메라 수(active_count)
- 계산식: 사용률은 현재 수집값 그대로 표시, 카메라 상태는 active_count / total_count 형태로 표시
- 표시 규칙: 미수집 값은 null, 연결 안 되면 disconnected
```

### 중단 좌측 FPS & Latency 차트 + 수치 박스

```text
[FPS & Latency]
- 시간에 따른 FPS와 지연시간 변화를 보여주는 차트와 현재 수치 박스
- 필요 데이터: 측정 시각(measured_at), FPS(fps), 지연시간(latency_ms), 최신 FPS(latest.fps), 최신 지연(latest.latency_ms)
- 계산식: 시계열 값은 시간순으로 누적, 필요 시 YOLO/OCR/네트워크 지연을 세부 항목으로 분리
- 표시 규칙: null은 0으로 대체하지 않고 경고 임계값 초과 시 색상 강조
```

### 중단 우측 저신뢰도 OCR 피드

```text
[저신뢰도 OCR 피드]
- 신뢰도가 낮은 OCR 결과만 모아서 검수하는 피드
- 필요 데이터: 평균 신뢰도(average_confidence_pct), 촬영 시각(captured_at), 구역명(zone_name), 신뢰도(confidence_pct), 썸네일(thumbnail_url)
- 계산식: 임계값 이하 confidence 결과만 필터링
- 빈 상태: 데이터 없으면 items=[], average_confidence_pct=null
```

### 하단 성능 및 알림 로그

```text
[성능/알림 로그]
- 성능 경고와 시스템 알림을 시간순으로 보여주는 로그 테이블
- 필요 데이터: 발생 시각(occurred_at), 분류(category), 이벤트 유형(event_type), 대상(target), 심각도(severity), 메시지(message)
- 정렬 규칙: 최신순
- 표시 규칙: critical 행은 색상 또는 배경으로 강조
```

---

## 8.6 시스템 로그 (System Logs)

### 로그 필터 및 검색 (Log Filters & Search)

```text
[로그 필터 바]
- 시스템 전체 로그를 효율적으로 조회하기 위한 다중 필터 영역
- 필요 데이터: 카테고리(category: [STOCK, AI, HW]), 심각도(severity: [INFO, WARN, ERROR]), 검색어(search_query)
- 표시 규칙: 필터 변경 시 즉시 목록 갱신(Auto-refresh) 또는 조회 버튼 트리거
```

### 통합 로그 테이블 (Unified Log Table)

```text
[통합 로그 리스트]
- 필터 조건에 따라 조회된 시스템 이벤트의 상세 리스트
- 필요 데이터: 발생 시각(timestamp), 카테고리(category), 이벤트명(event_name), 상세 메시지(message), 심각도(severity)
- 데이터 형태: [{ timestamp, category, eventName, message, severity }]
- 표시 규칙:
  * severity='ERROR' 인 경우 행 배경색 또는 텍스트를 빨간색으로 강조
  * category별로 서로 다른 아이콘 배정
```

### 로그 데이터 내보내기 (Log Export)

```text
[CSV/Excel 내보내기]
- 현재 필터링된 조건의 로그 데이터를 파일로 추출
- 필요 데이터: 내보내기 작업 ID(export_id), 파일 다운로드 URL(download_url)
- 처리 규칙: 서버에서 파일 생성이 완료되면 브라우저를 통해 다운로드 실행
```
