# pipeline/pipeline.py

from datetime import date

from detectors.person_detector import PersonDetector
from detectors.tracker import Tracker
from detectors.pose_estimator import PoseEstimator
from logic.roi_checker import ROIChecker
from logic.approach_judge import ApproachJudge
from logic.candidate_estimator import CandidateEstimator
from logic.scope_selector import ScopeSelector
from logic.fefo_checker import FEFORuleChecker
from api.external_api import ExternalInventoryAPI
from models.schemas import EventResult, PersonContext
from utils.logger import log


class AIPipeline:
    def __init__(self) -> None:
        self.person_detector = PersonDetector()
        self.tracker = Tracker()
        self.pose_estimator = PoseEstimator()
        self.roi_checker = ROIChecker()
        self.approach_judge = ApproachJudge()
        self.candidate_estimator = CandidateEstimator()
        self.scope_selector = ScopeSelector()
        self.fefo_checker = FEFORuleChecker()
        self.external_api = ExternalInventoryAPI()

    def run(self, frame) -> list[EventResult]:
        """
        하나의 frame을 입력받아
        전체 AI 파이프라인을 순서대로 실행한다.
        """
        results: list[EventResult] = []

        log("1. 사람 탐지 시작")
        detections = self.person_detector.detect(frame)

        log(f"   탐지 결과 수: {len(detections)}")

        log("2. 사람 추적 시작")
        tracks = self.tracker.update(detections)

        for track in tracks:
            log(f"3. person_id={track.person_id} 처리 시작")

            roi_overlap = self.roi_checker.calculate_overlap(track)
            pose_result = self.pose_estimator.estimate(frame, track)

            person_context = PersonContext(
                person_id=track.person_id,
                bbox=track.bbox,
                roi_overlap=roi_overlap,
                dwell_time=2.3,  # 현재는 테스트용 고정값
                motion_detected=pose_result["motion_detected"],
                state="approach_waiting",
            )

            log(
                f"   ROI overlap={person_context.roi_overlap}, "
                f"dwell_time={person_context.dwell_time}, "
                f"motion={person_context.motion_detected}"
            )

            approached = self.approach_judge.is_approached(
                roi_overlap=person_context.roi_overlap,
                dwell_time=person_context.dwell_time,
                motion_detected=person_context.motion_detected,
            )

            if not approached:
                log(f"   {track.person_id}: 접근 확정 실패")
                results.append(
                    EventResult(
                        event_type="no_event",
                        person_id=track.person_id,
                        message="접근 확정 조건 불충족",
                    )
                )
                continue

            log(f"   {track.person_id}: 접근 확정 성공")
            person_context.state = "approach_confirmed"

            candidate_cells = self.candidate_estimator.estimate(pose_result)
            person_context.candidate_cells = candidate_cells

            analysis_scope = self.scope_selector.select(candidate_cells)
            person_context.analysis_scope = analysis_scope
            person_context.state = "analysis_scope_selected"

            log(
                f"   candidate_cells={[c.cell_id for c in candidate_cells]}, "
                f"analysis_scope={analysis_scope}"
            )

            api_response = self.external_api.analyze_inventory(
                analysis_scope=analysis_scope,
                candidate_cells=[cell.cell_id for cell in candidate_cells],
            )

            event_type = api_response["event_type"]
            message = f"API 결과 기반 이벤트 생성: {event_type}"

            if event_type == "replenishment":
                expiration_info = api_response["expiration_info"]

                existing_front = date.fromisoformat(expiration_info["existing_front"])
                new_front = date.fromisoformat(expiration_info["new_front"])

                fefo_status = self.fefo_checker.check_replenishment_fefo(
                    existing_front_expiration=existing_front,
                    new_front_expiration=new_front,
                )

                message += f", FEFO={fefo_status}"

            results.append(
                EventResult(
                    event_type=event_type,
                    person_id=track.person_id,
                    analysis_scope=analysis_scope,
                    message=message,
                )
            )

        return results