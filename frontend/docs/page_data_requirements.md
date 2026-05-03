# Page Data Requirements (v2)

이 문서는 AURA v2 페이지 구현에 필요한 데이터 그룹과 필드 후보를 v2 페이지 번호 체계(00–11) 기준으로 정리합니다. 11장 와이어프레임 기준의 V1 보존본은 `frontend/docs/V1/page_data_requirements_v1.md`에서 확인합니다.

- 이 문서는 내부 설계용 데이터 카탈로그입니다. 페이지별 필요 필드와 Mock/API 후보를 폭넓게 관리합니다.
- 백엔드 전달용 명세는 `data_specification.md`에서 관리합니다.
- 화면 영역 / UI 블록은 `page_layout_outline.md`에서 관리합니다.
- 권한별 메뉴와 접근 범위는 `role_based_ia.md`를 우선합니다.
- Capacity / Target Qty / 상태 판정 공식은 `metric_definitions.md`를 단일 기준으로 봅니다.

## 1. 공통 데이터

| 그룹 | 필드 | 설명 |
|---|---|---|
| User | userId, name, email, roleCode, roleName | 로그인 사용자 |
| Access Scope | companyId, regionId, warehouseIds, zoneIds, sectionIds | 사용자가 접근 가능한 범위 |
| Current Scope | selectedCompanyId, selectedRegionId, selectedWarehouseId, selectedZoneId, selectedSectionId | 현재 화면에서 선택된 조회 범위 |
| Permission | canInviteUser, canAssignPermission, canManageCompany, canRequestRefill, canHandleAlert | UI 액션 권한 |
| 기간 | preset (today / 1w / 1m / custom), from, to, comparisonRange | 기간 선택과 비교 기간 |
| Header Status | lastFullScanAt, updatedAt, dataAsOf | 정기 스캔 / 화면 갱신 / 데이터 기준 시각 |
| 상태값 공통 | normal, below_target, low_stock, empty / pending, in_process, completed, cancelled / low, medium, high, critical | 재고 / Alert 상태 / 우선순위 공통 |
| 이미지/파일 | imageUrl, thumbnailUrl, downloadUrl, snapshotUrl | 원본 이미지, 썸네일, 다운로드 |
| 이벤트 공통 | eventId, eventType, occurredAt, beforeQty, afterQty, qtyDelta, snapshotUrl | 이벤트 / Alert 공통 필드 |

## 2. 00 Auth

| 그룹 | 필드 | 설명 |
|---|---|---|
| Login Request | loginId 또는 email, password | 로그인 입력 (회원가입 없음) |
| Login Response | accessToken, refreshToken, user, scope, permissions | 로그인 성공 결과 |
| Reset Request | email, requestedAt, status | 관리자에게 비밀번호 재설정 요청 |
| Reset Status | requestId, status, message | 요청 접수 여부 (실제 임시 비밀번호 발급은 관리자 처리) |

## 3. 01 Dashboard

| 그룹 | 필드 | 설명 |
|---|---|---|
| Period | periodType, startDate, endDate, compareStartDate, compareEndDate | 기간 및 비교 기간 |
| Scan Summary | lastFullScanAt, updatedAt | 마지막 정기 스캔 / 화면 갱신 |
| Inbound 카드 | inboundCaseCount, inboundUnitCount, inboundDeltaRate, inboundTopItems[] | 선택 기간 입고 요약과 상위 SKU |
| Outbound 카드 | outboundCaseCount, outboundUnitCount, outboundDeltaRate, outboundTopItems[] | 선택 기간 출고 요약과 상위 SKU |
| Validity 카드 | riskItemCount, withinDays, increasedCount, validityTopList[] | 임박/위험 유통기한 요약 |
| Capacity 카드 | targetCoverage, belowTargetSkuCount, totalShortageQty, capacityRiskTopList[] | Target Qty 대비 현재 재고 충족 상태 |
| Stock Watchlist | skuId, displayName, location, currentQty, targetQty, shortageQty, capacityStatus, reasonCode, updatedAt | Target Qty 미달, 반복 부족 등 확인 필요 SKU |
| Zone Summary | zoneId, zoneName, status, belowTargetSkuCount | 보조 영역 Zone 카드 |
| Alert Summary | actionableAlertCount, criticalAlertCount, recentAlerts[] | 조치 필요 알림 요약 |

> Capacity 관련 필드와 상태 판정은 `metric_definitions.md` 단일 기준을 따릅니다.

## 4. 02 Inventory - SKU

### 02-1 SKU List

| 그룹 | 필드 | 설명 |
|---|---|---|
| 조회 조건 | scope, warehouseIds, zoneIds, searchQuery, statusFilter, sortKey, page, pageSize | 권한별 조회, 검색, 정렬, 페이지네이션 (기본 pageSize 10) |
| SKU Row | skuId, displayName, currentQty, locationLabel, status | 목록 row |
| 위치 요약 | skuId, zoneId, zoneName, sectionId, sectionName | 표시용 위치 |
| Selection | selectedSkuIds[] | 보충 요청 활성화 기준 |

### 02-2 SKU Detail

| 그룹 | 필드 | 설명 |
|---|---|---|
| SKU 기본 | skuId, displayName, category, supplier, uom | 상품 메타 |
| 현재 상태 | currentQty, targetQty (또는 baselineQty 내부), shortageQty, status, lastUpdatedAt | 현재 재고 / Target 대비 상태 |
| 위치 | warehouseId, zoneId, zoneName, sectionId, sectionName, locationLabel | SKU 배치 위치 |
| Stock Trend | date, qty, inboundQty, outboundQty | 수량 변화 |
| Recent Stock Events | eventId, eventType, occurredAt, qtyDelta, resultQty, snapshotUrl, changedBy | 최근 이벤트 |
| Validity Summary | nearestExpiryDate, lotCount, d30Qty, d7Qty, validityItems[] | Lot/Batch 기반 유통기한 요약 |
| 관련 Alert | alertId, alertType, severity, status | SKU와 연결된 조치 필요 알림 |

### 02-3 Refill Request

| 그룹 | 필드 | 설명 |
|---|---|---|
| Refill Request | requestId, skuIds[], requestedQty, reason, requestedBy, requestedAt, status | 현장 → 운영 관리자 보충/발주 요청 |

## 5. 03 Inventory - Zone / Section

Zone / Section은 공간 기반 재고 상태와 현장 이벤트 이력을 담당합니다.

### 03-1 Zone Overview - All Zones

| 그룹 | 필드 | 설명 |
|---|---|---|
| Zone 카드 | zoneId, zoneName, sectionCount, status, belowTargetSkuCount, lowStockSectionCount | 통합 보기 |
| Cross-Zone Watchlist | zoneId, sectionId, skuId, displayName, issueType, currentQty, shortageQty, status | Zone 간 확인 필요 항목 |

### 03-2 Zone Detail - Selected Zone

| 그룹 | 필드 | 설명 |
|---|---|---|
| Zone 기본 | zoneId, zoneName, warehouseId, status, lastUpdatedAt | Zone 헤더 |
| Section Layout | sectionId, sectionName, x, y, width, height, status | 2D 좌표 (Section이 최소 단위) |
| Layout 표시 | sectionId, skuIds[], skuCount, status, riskLevel | Section 박스 최소 정보 |
| Selected Section 패널 | sectionId, mainSkuId, mainSkuName, currentQty, targetQty, skuCount | 우측 요약 |
| Recent Section Events | eventId, sectionId, eventType, skuId, qtyDelta, occurredAt, snapshotUrl | 하단 이벤트 |

### 03-3 Section Detail

| 그룹 | 필드 | 설명 |
|---|---|---|
| Section 기본 | sectionId, sectionName, zoneId, zoneName, warehouseId, status, lastUpdatedAt | Section 헤더 |
| 수량 상태 | currentQty, targetQty, shortageQty, mainSkuId, mainSkuName | 요약 카드 |
| Quantity Visualization | unitCount, unitDisplayMode | 실제 좌표가 아닌 수량 시각화 (`Quantity visualization only`) |
| Section SKU List | skuId, displayName, currentQty, status | Section 안 SKU 목록 |
| Section Events | eventId, eventType, skuId, qtyDelta, beforeQty, afterQty, occurredAt, snapshotUrl, source | 이벤트 (inbound / outbound / count_change / picking / placing / abnormal) |
| 행동 이벤트 | eventId, sectionId, detectedAction, confidence, snapshotUrl | picking / placing / abnormal 행동 이벤트 |
| Snapshot | eventId, snapshotUrl, beforeImg, afterImg | 이벤트 근거 이미지 |
| Related Alerts | alertId, alertType, description, priority, status | 연결된 알림 |
| 장비 상태 요약 | cameraStatus, streamStatus, lastHeartbeat | 현장 조치가 필요한 장비 요약 |

Shelf, shelfCode, Bin 필드는 사용하지 않습니다. Section 내부 하위 좌표는 1차 기준에서 제외합니다.

## 6. 04 Validity Tracking

| 그룹 | 필드 | 설명 |
|---|---|---|
| 필터 | searchQuery, baseDays, statusFilter, zoneId, sectionId | 조회 조건 |
| Validity Row | validityItemId, skuId, lotId, batchId, displayName, expiryDate, dDay, qty, locationLabel, status | `SKU + Lot/Batch + expiryDate` row |
| Batch / Lot 재고 | skuId, lotId, batchId, receivedAt, expiryDate, currentQty, zoneId, sectionId | 같은 SKU 안의 다른 유통기한 묶음 |
| FEFO Signal | skuId, expectedLotId, expectedExpiryDate, pickedLotId, pickedExpiryDate, violationType, violationAt | 선기한 선출 준수/위반 |
| 촬영 원본 이미지 | imageId, originalImageUrl, thumbnailUrl | 장비 `shot-image` 또는 저장소 JPEG |
| 분석 서버 응답 | scan_id, mode, next_action, next_action_mm, reason, target_slot_id, read_success_count, read_fail_count | 이미지 업로드 후 반환 |
| OCR 후보 (보류) | imageId, detectedText, detectedSku, detectedQty, capturedAt, confidence, cropImageUrl, requiresReview | 분석 서버가 별도 필드로 제공할 경우 사용 |
| 수동 보정 | expiryId, newExpiryDate, reason, updatedBy, updatedAt | 유통기한 수동 수정 |

### 분석 서버 응답 예시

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

이 응답은 OCR 원문 텍스트 전체가 아니라 분석 진행 상태와 다음 장비 제어 지시값입니다. SKU/유통기한/수량 판독값이 별도 필드로 내려오는지는 추가 확인이 필요합니다.

## 7. 05 Alert List

| 그룹 | 필드 | 설명 |
|---|---|---|
| Alert Summary | pendingCount, inProcessCount, completedCount, criticalCount | 상단 chips |
| Alert Row | alertId, alertType, description, locationLabel, status, priority, createdAt, updatedAt | 테이블 row |
| 위치 정보 | customerId, branchId, warehouseId, zoneId, sectionId | Alert 발생 위치 |
| 재고 부족 | skuId, currentQty, targetQty, shortageQty | stock_shortage Alert |
| 유통기한 임박 | skuId, lotId, batchId, expiryDate, dDay, currentQty | validity_risk Alert |
| 장비 이상 | deviceId, deviceType, deviceStatus, lastHeartbeat | device_issue Alert |
| 이상 행동 | eventId, detectedAction, anomalyType, confidence | abnormal_access Alert |
| 재고 전후 변화 | relatedSkuId, beforeQty, afterQty, qtyDelta | Alert와 연결된 재고 변화 |
| Alert Evidence | eventId, snapshotUrl, relatedSkuId, relatedZoneId, relatedSectionId | 근거 데이터 |
| Alert Action | status, handledBy, handledAt, statusBefore, statusAfter, comment | 처리 이력 |

| alertType | 설명 |
|---|---|
| `stock_shortage` | 기준 재고 미달 |
| `validity_risk` | 유통기한 / 사용 가능 기간 위험 |
| `device_issue` | 장비 이상 |
| `abnormal_access` | 비정상 접근 또는 이상 행동 |

## 8. 06 Alert Settings

| 그룹 | 필드 | 설명 |
|---|---|---|
| 설정 Scope | customerId, branchId, warehouseId, zoneId, sectionId, skuId | 기준 적용 범위 |
| Stock Threshold | skuId, productName, currentQty, targetQty, alertWhen | SKU별 목표 수량 (UI 노출용) |
| Stock Threshold (내부) | skuId, baselineQty, criticalQty, defaultSafeQty | 내부 계산 필드. UI에는 노출 자제 |
| 공간 보조 표시 | sectionId, sectionFilledPercent | Zone Detail 보조값 (부족 Alert 기본 기준 아님) |
| Validity Rule | enabled, warningDays, criticalDays | 유통기한 알림 기준 |
| Device Rule | enabled, heartbeatTimeoutSec, streamTimeoutSec, collectionDelayMin | 장비 알림 기준 |
| Abnormal Access Rule | enabled, detectionRule, abnormalConfidenceThreshold, requiresAction | 이상 행동 알림 기준 |
| 설정 이력 | updatedBy, updatedAt | 변경 이력 |

UI에서는 `Target Qty`, `Below Target`, `Critical` 등 조치 중심 용어를 우선합니다.

## 9. 07 Operational Stats

| 그룹 | 필드 | 설명 |
|---|---|---|
| Scope/Period | scope, period, comparisonRange | 조회 조건 |
| KPI 카드 | inboundTop, outboundTop, shortageCandidates (skuCount, totalShortageQty), fieldRequests (pendingCount, urgentCount) | 상단 요약 |
| Inbound/Outbound Trend | date, inboundUnits, outboundUnits, periodBuckets | 입출고 흐름 |
| Shortage Top 3 | skuId, displayName, shortageQty, repeatedCount, severity, shortageReason, rank | 부족 상위 |
| Validity Risk Top 3 | skuId, lotId, batchId, displayName, expiryDate, dDay, currentQty, rank | 유통기한 위험 상위 |
| 반복 부족 SKU | skuId, shortageCount, averageShortageQty, latestShortageAt | 반복 부족 |
| 재고 소진 지표 | skuId, depletionRate, averageDailyOutbound, expectedDepletionDays, periodBuckets | 소진 속도 |
| 유통기한 위험 Zone | zoneId, expiringCount, criticalCount, warningCount | Zone별 위험 |
| 현장 조치 현황 | assigneeId, pendingCount, resolvedCount, averageResolutionTime | 담당자/Zone별 처리 현황 |
| Field Request | requestId, title, requestedBy, skuId, requestedQty, status, priority, createdAt | 현장 요청 목록 |
| Operational Decision Candidate | skuId, signal, evidence, suggestedAction, status, ruleId, reasonCode | rule-based 판단 후보 |
| 보충/발주 후보 | skuId, suggestedReplenishQty, reasonCode, suggestedAction | 보충 검토 후보 |
| 발주 품목 (placeholder) | skuId, displayName, requestedQty, orderStatus, apiIntegrationStatus | MVP API 미연동 |
| 보고서 생성 | reportId, scope, period, requestedBy, generatedAt, summary, downloadUrl, status | AI 보고서 후보 |

## 10. 08 AI Monitoring Console

| 그룹 | 필드 | 설명 |
|---|---|---|
| Camera Status | cameraId, cameraName, zoneId, sectionId, streamStatus, lastHeartbeat, fps, latencyMs | OAK-D / 카메라 상태 |
| Plotter Status | plotterId, xMm, yMm, zMm, positionType, currentSectionId, scanStatus, lastMoveAt | 플로터 위치 / 상태 |
| Scan Result | scanId, mode, nextAction, nextActionMm, reason, targetSlotId, readSuccessCount, readFailCount | 분석 서버 응답 요약 |
| AI 성능 | modelVersion, detectionAccuracy, falsePositive, falseNegative | 모델 성능 지표 |
| OCR 성능 | averageConfidence, lowConfidenceCount, failedCount | 분석 서버가 confidence 제공 시 |
| Performance | measuredAt, fps, latencyMs | 실시간 처리 성능 |
| Device Telemetry | deviceId, cpuUsage, cpuTemp, gpuUsage, memoryUsage, errorCode | 장비 상태 |
| Connection | mqttStatus, mqttTimeout, disconnectCount | MQTT / 네트워크 |
| 실패 데이터 | rawImageUrl, cropImageUrl, errorLog | 분석 실패 확인 후보 |
| Detection / Motion Event | eventId, eventType, occurredAt, cameraId, zoneId, sectionId, detectedAction, confidence, snapshotUrl, actionRequired | 행동 이벤트 |
| System Log | logId, timestamp, category, eventName, message, severity, deviceId, cameraId, modelVersion, requestId, stackTrace | 원본 로그 |

재고 운영 데이터(skuId, currentQty, targetQty 등)와 장비 원시 상태 데이터는 분리합니다.

## 11. 09 Account Profile

| 그룹 | 필드 | 설명 |
|---|---|---|
| Profile | userId, name, email, roleName, accessScopeLabel | 내 정보 |
| Password Change | currentPassword, newPassword | 비밀번호 변경 |
| Preferences (Post-MVP) | language, theme | 선택 설정 |

## 12. 10 User Management

| 그룹 | 필드 | 설명 |
|---|---|---|
| User Row | userId, name, email, roleCode, roleName, status, accessScopeLabel, lastLoginAt | 사용자 목록 |
| Invitation | email, roleCode, scope, invitedBy, expiresAt | 사용자 초대 |
| Permission Assignment | targetUserId, roleCode, companyId, regionId, warehouseIds, zoneIds | 권한 부여 |
| 권한 변경 이력 | actionId, actorId, targetUserId, actionType, beforeRole, afterRole, changedAt | 감사 로그 |

운영 관리자는 본인 Scope 이하만 권한 부여 가능. 현장 재고 관리자는 창고 2개 이상을 배정받지 않습니다.

## 13. 11 Company Management

| 그룹 | 필드 | 설명 |
|---|---|---|
| Company | companyId, companyName, status | 고객사 |
| Region | regionId, regionName, companyId | 지역 / 지점 |
| Warehouse | warehouseId, warehouseName, regionId | 창고 |
| Zone | zoneId, zoneName, warehouseId | Zone |
| Section | sectionId, sectionName, zoneId, x, y, width, height, status | Section 구조 (좌표 포함) |
| Operator Assignment | userId, companyId, regionIds, warehouseIds, zoneIds | 운영 관리자 배정 |

## 14. Post-MVP / 보류 후보 데이터

| 그룹 | 필드 | 설명 |
|---|---|---|
| 발주 요청 | orderRequestId, skuId, requestedQty, reason, requestedBy, requestedAt | 현장 요청 또는 시스템 후보 |
| 발주 승인 | approvedBy, approvalStatus, approvedAt, rejectedReason | 운영 관리자 승인/반려 |
| 발주 API 연동 | externalOrderId, apiStatus, requestedPayload, responsePayload | Post-MVP 외부 발주 API |
| 보고서 다운로드 | reportId, generatedAt, downloadUrl, status | 보고서 생성 / 다운로드 |
| 예측 데이터 | skuId, predictedDepletionDate, recommendedRefillQty, modelVersion | 예측 모델 도입 시 |
| OCR 확장 | confidence, cropImageUrl, correctionStatus | 분석 서버 응답 확정 후 |

## 15. AI Monitoring / OAK-D / Plotter 데이터 분리 의미

재고 화면과 AI 모니터링 콘솔은 데이터 목적이 다릅니다.

| 구분 | 필요 데이터 | 사용 화면 |
|---|---|---|
| 재고 운영 데이터 | skuId, currentQty, targetQty, zoneId, sectionId, alertStatus, snapshotUrl | Dashboard, Inventory, Zone, Validity, Alerts |
| 장비 원시 상태 | cameraId, streamStatus, lastHeartbeatAt, fps, latencyMs, cpuUsage | AI Monitoring Console |
| Plotter 상태 | xMm, yMm, zMm, currentSectionId, nextAction, nextActionMm, reason | AI Monitoring Console |
| 스캔 상태 | scanId, mode, readSuccessCount, readFailCount, targetSlotId | AI Monitoring Console |

이 분리를 명확히 해두면 백엔드에서 “운영 화면 API”와 “장비/모니터링 API”의 책임을 나누기 쉽습니다.
