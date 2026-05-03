# 페이지 데이터 요구사항 Outline

## 1. 문서 목적

이 문서는 페이지를 설계하거나 Mock/API 응답을 정의할 때 필요한 데이터 그룹과 필드를 정리합니다.

- 페이지 역할, 기능 경계, drill-down 흐름은 `page_feature_outline.md`에서 관리합니다.
- 화면 영역과 UI 블록은 `page_layout_outline.md`에서 관리합니다.
- 이 문서에서는 API 응답 또는 Mock 데이터 설계에 필요한 필드만 중심으로 둡니다.

## 2. 공통 데이터

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Scope | customerId, branchId, warehouseId, zoneId, sectionId | 권한과 필터 기준 |
| 기간 | preset, from, to, comparisonRange | 기간 선택과 비교 기간 |
| 사용자 권한 | userId, role, assignedWarehouseId, assignedZoneIds, accessibleScope | 권한별 데이터 접근 범위 |
| 상태값 | normal, warning, critical, pending, in_process, completed, cancelled | 화면 공통 상태 |
| 이벤트 공통 | eventId, category, severity, occurredAt, zoneId, title, message, status | 이벤트/Alert 공통 필드 |
| 이미지/파일 | imageUrl, thumbnailUrl, downloadUrl | 원본 이미지, 썸네일, 다운로드 파일 |

## 3. Dashboard

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 조회 조건 | scope, period, comparisonRange, dataAsOf, batchUpdatedAt | 현재 조회 범위, 비교 기준, 데이터 기준 시각 |
| Inbound 카드 | inboundCount, inboundQty, comparisonRate | 선택 기간 입고 건수/수량/증감률 |
| Outbound 카드 | outboundCount, outboundQty, comparisonRate | 선택 기간 출고 건수/수량/증감률 |
| Validity 카드 | expiringSkuCount, baseDays, increasedCount | 유통기한/사용 가능 기간 위험 현황 |
| Capacity 카드 | belowBaselineSkuCount, totalShortageQty, underfilledSectionCount, capacityRiskCount | SKU별 기준 재고 대비 부족 현황 |
| Top List | topInboundSkuList, topOutboundSkuList, validityTopList, stockWatchlist, capacityRiskTopList | 하단 리스트 및 drill-down 대상 |

### Capacity 계산 기준

현재 `baselineQty` 또는 `safeQty`는 Alert Settings에서 설정하는 최소 안전 재고 기준입니다. 이는 최대 적재량이나 물리적 공간 용량이 아니므로, 아래 공식을 공식 Capacity 지표로 사용하지 않습니다.

```text
capacityUtilizationRate = sum(currentQty) / sum(baselineQty)  // MVP 공식 지표로 사용하지 않음
```

1차 구현에서는 Capacity를 기준 재고 대비 부족 현황으로 봅니다.

```text
belowBaselineSkuCount = count(sku where currentQty < baselineQty)
shortageQty = max(baselineQty - currentQty, 0)
totalShortageQty = sum(shortageQty)
```

`underfilledSectionCount`는 Section의 물리적 적재율이 아니라, 기준 재고보다 부족한 SKU가 1개 이상 있는 Section 수입니다. Dashboard KPI 카드에는 기본 노출하지 않고, 필요 시 Stock Watchlist나 Zone Detail 보조 지표로 사용합니다.

```text
underfilledSectionCount = count(section where any SKU.currentQty < SKU.baselineQty)
```

따라서 1차 구현에 필요한 기준 데이터는 SKU별 `baselineQty` 또는 `safeQty`입니다. SKU별 부피, 최대 적재량, Section별 물리 용량이 없으므로 실제 공간 활용률은 계산하지 않습니다.

`stockWatchlist`는 Validity 위험을 제외하고, 재고/Capacity 중심 항목만 담습니다.

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Stock Watchlist | skuId, displayName, currentQty, baselineQty, shortageQty, reasonCode, updatedAt | 기준 재고 미달, 부족 수량, 반복 부족 등 현장 관리자가 확인해야 하는 재고 중심 항목 |

## 4. Inventory

Inventory는 SKU 리스트와 SKU 상세 화면/창 중심입니다. Zone / Section 배치 데이터는 `Zone Detail`에서 관리합니다.

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 조회 조건 | scope, warehouseId, zoneIds, searchQuery, sortKey | 권한별 조회 범위, 검색, 정렬 |
| SKU 목록 | skuId, name, displayName, currentQty, status | SKU별 재고 목록 |
| 위치 요약 | skuId, zoneId, zoneName, sectionId, sectionName, locationLabel | SKU가 배치된 위치 요약. 상세 연결은 추후 도입 후보 |
| SKU 선택 | selectedSkuIds | 보충/발주 요청 대상 SKU 선택 |
| SKU 상세 | skuId, currentQty, safeQty, status, lastUpdatedAt, relatedAlertCount | SKU row 클릭 후 상세 화면/창에서 사용하는 기본 정보 |
| SKU 그래프 | skuId, periodBuckets, qtySeries | SKU 상세 화면/창에서 보여주는 수량 변화 trend chart |
| 재고 이벤트 이력 | historyId, skuId, eventType, beforeQty, afterQty, qtyDelta, changedAt, changedBy | SKU 기준 최근 입고/출고/수량 변경 이력 |
| 보충/발주 요청 | requestId, skuId, requestedQty, reason, requestedBy, status | 현장 재고 관리자가 재고 운영 관리자에게 보내는 요청 |
| 관련 Alert | alertId, alertType, severity, status | SKU와 연결된 조치 필요 알림 |

## 5. Expiry Tracking / FEFO

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 유통기한 임박 | skuId, name, expiryDate, dDay, status, zoneId, sectionId | 임박/만료 SKU 목록 |
| 촬영 원본 이미지 | imageId, originalImageUrl, thumbnailUrl | 장비 `shot-image` 또는 내부 저장소에 보관된 원본 JPEG |
| 분석 서버 스캔 응답 | scan_id, mode, next_action, next_action_mm, reason, target_slot_id, read_success_count, read_fail_count | 이미지 업로드 후 반환되는 현재 분석 상태와 다음 장비 이동 지시값 |
| OCR / 판독 최소 후보 | imageId, detectedText, detectedSku, detectedQty, capturedAt | 1차 설계에서 이미지 기준으로 받을 수 있다고 보는 최소 후보 필드. 업체 응답에 포함되는지 별도 확인 필요 |
| OCR 확장 후보 | confidence, cropImageUrl, correctionStatus | 분석 서버가 실제로 제공하는 경우에만 추가 |
| FEFO 지표 | fefoRate, violationCount, violationSkuList | FEFO 준수율과 위반 현황 |
| FEFO 위반 | fefoViolationId, skuId, violationAt, wrongItem, expectedItem, roiId | FEFO 위반 상세 |
| 수동 수정 | expiryId, newExpiryDate, reason, updatedBy, updatedAt | 유통기한 수동 보정 |

### 분석 서버 스캔 응답 예시

```json
{
  "scan_id": 101,
  "mode": "overview",
  "next_action": "MOVE_LEFT",
  "next_action_mm": 80,
  "reason": "retry_target_is_on_left_side",
  "target_slot_id": 2,
  "read_success_count": 7,
  "read_fail_count": 1
}
```

| 필드 | 설명 |
|---|---|
| scan_id | 현재 스캔 작업 ID |
| mode | 현재 분석 단계. `overview` 또는 `retry` |
| next_action | 다음 장비 이동 방향 |
| next_action_mm | 다음 이동 거리(mm) |
| reason | 해당 action을 반환한 이유 |
| target_slot_id | 재확인이 필요한 target slot ID |
| read_success_count | 판독 성공 개수 |
| read_fail_count | 판독 실패 개수 |

이 응답은 OCR 원문 텍스트 전체가 아니라, 이미지 업로드 후의 분석 진행 상태와 다음 장비 제어 지시값입니다. SKU ID, 유통기한 텍스트, 수량 같은 실제 판독 결과가 별도 필드로 내려오는지는 추가 확인이 필요합니다.

## 6. Zone Detail

Zone Detail은 공간 기반 재고 상태와 Section 상세의 현장 이벤트 이력을 담당합니다.

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Zone 기본 정보 | zoneId, zoneName, warehouseId, status, assigneeId, updatedAt | Zone 헤더 정보 |
| 2D Layout | layoutId, sectionId, sectionName, x, y, width, height, shelfCode | 2D 렌더링 좌표와 실제 Section 연결 |
| Layout 표시 정보 | sectionId, skuIds, skuCount, status, riskLevel | 2D Layout 박스에 표시할 최소 정보 |
| Section 상세 | sectionId, skuId, name, currentQty, safeQty, status, positionLabel | Section 클릭 후 상세 화면/창에서 보여줄 SKU 배치 |
| Section 이벤트 이력 | eventId, sectionId, eventType, occurredAt, beforeQty, afterQty, qtyDelta, source | Section 상세 안에서 조회하는 입고/출고/수량 변경 이벤트 |
| 행동 이벤트 | eventId, sectionId, detectedAction, confidence, snapshotUrl | Section 상세 안에서 조회하는 picking, placing, abnormal 행동 이벤트 |
| Snapshot | eventId, snapshotUrl, beforeImg, afterImg | 이벤트 row 클릭 후 확인하는 CCTV 또는 촬영 이미지 |
| 관련 Alert | alertId, alertType, severity, status | 해당 Zone/Section과 연결된 조치 필요 알림 |
| 장비 상태 요약 | cameraStatus, streamStatus, lastHeartbeat | 현장 조치가 필요한 장비 상태 요약 |

## 7. Alerts

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| Alert 기본 | alertId, alertType, description, status, priority, createdAt, updatedAt | Alert 리스트 기본 컬럼 |
| 위치 정보 | customerId, branchId, warehouseId, zoneId, sectionId | Alert 발생 위치 |
| 재고 부족 | skuId, currentQty, safeQty, shortageQty | 재고 부족 Alert 데이터 |
| 유통기한 임박 | skuId, expiryDate, dDay | 유통기한 Alert 데이터 |
| 장비 이상 | deviceId, deviceType, deviceStatus, lastHeartbeat | 현장 조치가 필요한 장비 상태 |
| 이상 행동 | eventId, detectedAction, anomalyType, confidence | 이상 행동/비정상 접근 Alert 데이터 |
| 재고 전후 변화 | relatedSkuId, beforeQty, afterQty, qtyDelta | Alert와 연결된 재고 변화 |
| 근거 이미지 | snapshotUrl | 상황 확인용 CCTV 또는 촬영 snapshot |
| 조치 정보 | assigneeId, acknowledgedAt, resolvedAt, resolutionNote | 확인/처리 상태 |

### Alert 값 기준

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| alertType | shortage, expiry, device, abnormal | 재고 부족, 유통기한 임박, 장비 이상, 이상 행동 |
| status | pending, in_process, completed, cancelled | 미확인, 처리중, 해결완료, 취소됨 |
| priority | low, medium, high, critical | 우선순위 |

## 8. 알림 설정

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 설정 Scope | customerId, branchId, warehouseId, zoneId, sectionId, skuId | 기준 적용 범위 |
| 재고 부족 기준 | thresholdType, skuId, safeQty, criticalQty, defaultSafeQty | SKU별 안전 재고 / 위험 재고 기준 |
| 공간 보조 표시 | sectionId, sectionFilledPercent | Zone Detail에서 Section 상태를 보조적으로 보여주는 값. 부족 Alert의 기본 판정 기준은 아님 |
| 유통기한 기준 | dDayThreshold | 유통기한 임박 기준 |
| 장비 이상 기준 | heartbeatTimeoutSec, streamTimeoutSec, collectionDelaySec | 장비 이상 판정 기준 |
| 이상 행동 기준 | abnormalConfidenceThreshold, requiresAction | 이상 행동 알림 기준 |
| 설정 이력 | updatedBy, updatedAt | 알림 기준 수정 이력 |

## 9. Operational Stats

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 입고 Top 3 | skuId, displayName, inboundQty, rank | 선택 기간 입고 상위 SKU |
| 출고 Top 3 | skuId, displayName, outboundQty, rank | 선택 기간 출고 상위 SKU |
| 부족 재고 Top 3 | skuId, displayName, shortageQty, shortageReason, rank | 부족 상태 우선 확인 품목 |
| 유통기한 위험 Top 3 | skuId, displayName, expiryDate, dDay, rank | 유통기한이 짧거나 위험한 품목 |
| 반복 부족 SKU | skuId, shortageCount, averageShortageQty, latestShortageAt | 반복적으로 부족한 SKU |
| 재고 소진 지표 | skuId, depletionRate, averageDailyOutbound, expectedDepletionDays, periodBuckets | 소진 속도와 예상 소진일 |
| 입출고 흐름 | inboundQty, outboundQty, netChange, periodBuckets | 기간별 입고/출고 흐름 |
| 유통기한 위험 Zone | zoneId, expiringCount, criticalCount, warningCount | Zone별 유통기한 위험 |
| 현장 조치 현황 | assigneeId, pendingCount, resolvedCount, averageResolutionTime | 담당자/Zone별 Alert 처리 현황 |
| Rule 판단 | ruleId, ruleName, threshold, reasonCode, confidenceRule | rule-based 판단 기준 |
| 보충/발주 후보 | skuId, suggestedReplenishQty, reasonCode, suggestedAction | 보충 또는 발주 검토 후보 |
| 현장 요청 | requestId, requestedBy, skuId, requestedQty, reason, status | 현장 재고 관리자의 보충/발주 요청 |
| 요청 사항 리스트 | requestId, title, assigneeId, requestedAt, status | 현장 관리자 최근 요청사항 자세히 보기 |
| 발주 품목 | skuId, displayName, requestedQty, orderStatus, apiIntegrationStatus | 발주 신청 화면에서 사용할 품목. MVP에서는 API 미연동 placeholder |
| 보고서 생성 | reportId, requestedBy, generatedAt, downloadUrl, status | AI 보고서 생성/다운로드 후보 |

## 10. AI / System Performance

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| AI 성능 | modelVersion, detectionAccuracy, falsePositive, falseNegative | 모델 성능 지표 |
| OCR 성능 | averageConfidence, lowConfidenceCount, failedCount | 분석 서버가 confidence를 제공하는 경우의 OCR 성능 지표 |
| 스캔 진행 상태 | scan_id, mode, target_slot_id, read_success_count, read_fail_count | 분석 서버 스캔 응답 기반 진행/실패 현황 |
| FPS / Latency | measuredAt, fps, latencyMs | 실시간 처리 성능 |
| 장비 Telemetry | deviceId, cpuUsage, cpuTemp, gpuUsage, memoryUsage | 장비 상태 |
| Camera 상태 | cameraId, streamStatus, lastHeartbeat | 카메라 연결/스트림 상태 |
| 연결 상태 | mqttStatus, mqttTimeout, disconnectCount | MQTT/네트워크 상태 |
| 실패 데이터 | rawImageUrl, cropImageUrl, errorLog | 분석 실패 확인용 후보 데이터. cropImageUrl은 제공되는 경우에만 사용 |
| 다음 이동 지시 로그 | scan_id, next_action, next_action_mm, reason | 장비 제어 루프 확인용 분석 서버 응답 로그 |

## 11. System Logs

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 로그 검색 | category, severity, searchQuery, from, to | 검색 조건 |
| 로그 목록 | logId, timestamp, category, eventName, message, severity | 시스템 로그 목록 |
| 상세 정보 | deviceId, cameraId, modelVersion, requestId, stackTrace | 원인 분석 상세 정보 |
| 관련 이벤트 | linkedEventId, linkedSkuId | 이벤트/SKU 연결 후보. Alert와 직접 연결할지는 추후 결정 |
| 접근 로그 | userId, loginStatus, occurredAt, ipAddress | 사용자 접근 로그 |
| 재고 변경 로그 | skuId, beforeQty, afterQty, reason, changedBy | 시스템 재고 변경 로그 |
| 다운로드 | exportId, downloadUrl, requestedAt, status | 로그 다운로드 |

## 12. Account / Permission

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 사용자 | userId, name, email, role, isActive, createdAt, updatedAt | 사용자 기본 정보 |
| 권한 Scope | customerId, branchId, warehouseId, assignedZoneIds | 권한별 접근 범위 |
| 권한 옵션 | permissionLevel, canApprove, canManageUsers | 세부 권한 |
| 변경 이력 | changedBy, changedAt, beforeRole, afterRole | 권한 변경 이력 |

## 13. Post-MVP 발주 / 보고서 후보

| 데이터 그룹 | 필드 | 설명 |
|---|---|---|
| 발주 요청 | orderRequestId, skuId, requestedQty, reason, requestedBy, requestedAt | 현장 요청 또는 시스템 후보 |
| 발주 승인 | approvedBy, approvalStatus, approvedAt, rejectedReason | 운영 관리자 승인/반려 |
| 발주 API 연동 | externalOrderId, apiStatus, requestedPayload, responsePayload | Post-MVP 외부 발주 API 연동 |
| 보고서 | reportId, generatedAt, downloadUrl, status | 보고서 생성 및 다운로드 |
