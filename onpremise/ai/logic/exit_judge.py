from config.thresholds import EXIT_DWELL_SECONDS, EXIT_OVERLAP_THRESHOLD


# Manual test scenarios:
# - Person enters ROI -> ENTER
# - Person stays inside ROI for 2 seconds -> APPROACH_CONFIRMED
# - Person leaves ROI and overlap stays at 0 for 2 seconds -> EXIT
# - Person disappears from the frame for 2 seconds -> EXIT
# - After EXIT, entering ROI again should trigger ENTER again
class ExitJudge:
    def is_exit_candidate(self, roi_overlap: float, detection_missing: bool) -> tuple[bool, str | None]:
        if detection_missing:
            return True, "person_disappeared"

        if roi_overlap <= EXIT_OVERLAP_THRESHOLD:
            return True, "roi_overlap_zero"

        return False, None

    def is_exited(self, exit_duration: float) -> bool:
        return exit_duration >= EXIT_DWELL_SECONDS
