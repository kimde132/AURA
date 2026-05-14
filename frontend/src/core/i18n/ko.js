/**
 * Korean Dictionary
 * ─────────────────────────────────────────────────────────────
 * en.js의 키와 1:1 대응. 사전에 없는 키는 i18n 엔진이 영어 사전으로 자동 fallback.
 * 페이지 단위로 채워가며, 빈 항목은 영어가 노출됨.
 *
 * 정책: UI surface 한국어 표기 — Standard Qty / Below standard 등 어휘는
 *      영문 표기를 유지하지 않고 한국어 의미로 번역 (예: "기준 수량 미만").
 *      단, 와이어프레임/문서에서 강제로 영문 유지가 필요한 어휘는 별도 표기.
 */

export default {
  // ─── 06 Alert Settings ──────────────────────────────────
  'alertSettings.title': '알림 설정',
  'alertSettings.subtitle': 'SKU 기준 수량과 알림 규칙을 관리합니다.',
  'alertSettings.loading': '설정을 불러오는 중…',
  'alertSettings.errorTitle': '알림 설정을 불러오지 못했습니다.',
  'alertSettings.errorUnknown': '알 수 없는 오류',

  'alertSettings.thresholds.title': '재고 임계값',
  'alertSettings.thresholds.col.sku': 'SKU',
  'alertSettings.thresholds.col.productName': '상품명',
  'alertSettings.thresholds.col.currentQty': '현재 수량',
  'alertSettings.thresholds.col.standardQty': '기준 수량',
  'alertSettings.thresholds.col.triggerRule': '발동 조건',
  'alertSettings.thresholds.belowStandard': '기준 수량 미만',
  'alertSettings.thresholds.triggerHint': 'SKU별 발동 조건 — Post-MVP (백엔드 합의 후 편집 가능)',
  'alertSettings.thresholds.empty': '등록된 SKU 임계값이 없습니다.',

  'alertSettings.rules.title': '알림 규칙 설정',
  'alertSettings.rules.actionLabel': '액션:',
  'alertSettings.rules.actionHint': 'Post-MVP — 백엔드 합의 후 편집 가능',
  'alertSettings.rules.empty': '등록된 알림 규칙이 없습니다.',
  'alertSettings.rules.threshold': '임계값',

  'alertSettings.rules.stock_shortage.title': '재고 부족',
  'alertSettings.rules.stock_shortage.desc': '모니터링 중인 SKU의 재고가 설정된 기준 수량 아래로 떨어질 때 고우선순위 알림을 발송합니다.',
  'alertSettings.rules.stock_shortage.unit': '% (기준 대비)',

  'alertSettings.rules.validity_risk.title': '유통기한 임박',
  'alertSettings.rules.validity_risk.desc': '재고의 유통기한 또는 재교정일이 임박할 때 알림을 발송합니다.',
  'alertSettings.rules.validity_risk.unit': '일 전',

  'alertSettings.rules.device_issue.title': '장비 이상',
  'alertSettings.rules.device_issue.desc': '스캐닝 노드 또는 AI 카메라 피드 중단을 감지합니다.',
  'alertSettings.rules.device_issue.unit': '분 이상 오프라인',

  'alertSettings.rules.abnormal_access.title': '비정상 접근',
  'alertSettings.rules.abnormal_access.desc': '비정상 접근 시도 또는 정상 운영 시간 외 접근 패턴을 감지합니다.',
  'alertSettings.rules.abnormal_access.unit': '회',

  'alertSettings.action.push_notification': '푸시 알림',
  'alertSettings.action.dashboard_banner': '대시보드 배너',
  'alertSettings.action.daily_report_email': '일일 리포트 이메일',
  'alertSettings.action.sms_alert_ops_lead': 'SMS (운영 리드)',
  'alertSettings.action.log_only': '로그 기록',
  'alertSettings.action.notify_security': '보안 알림',

  'alertSettings.footer.thresholdOne': '임계값 {n}건',
  'alertSettings.footer.thresholdOther': '임계값 {n}건',
  'alertSettings.footer.ruleOne': '규칙 {n}건',
  'alertSettings.footer.ruleOther': '규칙 {n}건',
  'alertSettings.footer.unsavedPrefix': '미저장 변경 — ',
  'alertSettings.footer.allSaved': '모든 변경 사항이 저장되었습니다.',
  'alertSettings.footer.saveFailedPrefix': '저장 실패: ',
  'alertSettings.footer.reset': '기본값으로 되돌리기',
  'alertSettings.footer.save': '설정 저장',
  'alertSettings.footer.saving': '저장 중…',
};
