/**
 * Plotter Digital Twin spec — vision/sim/spec.json 사본 (FE inline).
 *
 * 단일 source는 vision/sim/spec.json. 본 파일은 그 사본 (build-time copy 대신 inline).
 * 값 갱신 시 두 곳을 함께 수정. 향후 vite plugin으로 build-time fetch 통합 권장.
 *
 * 검증 상태:
 *   ✅ frame.outer_width/height, strokes.x/y_mm, coordinate_system, sections
 *      → calibration.md §1~§3 + sections.yaml 정합
 *   ⚠️ camera (4K 기준 px/mm 재측정 필요), frame.outer_depth_mm null (STEP CAD 추출 미정)
 */

export const PLOTTER_SPEC = {
  frame: {
    outer_width_mm:  430,
    outer_height_mm: 620,
    outer_depth_mm:  300,  // 추정 — CAD 추출 후 갱신
  },
  strokes: {
    x_mm:           425,
    y_mm:           610,
    z_mm_back_safe:  55,
  },
  sections: [
    { id: 1, label: '하단 (section 1)', x_mm: 200, y_mm: 0,   z_mm: 0, demo_label: '타이레놀 500mg' },
    { id: 2, label: '상단 (section 2)', x_mm: 200, y_mm: 340, z_mm: 0, demo_label: '판콜에이' },
  ],
  head: {
    // 헤드 박스 크기 (시각화용 추정)
    width_mm:  60,
    height_mm: 40,
    depth_mm:  40,
  },
};
