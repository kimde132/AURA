from config.thresholds import EXIT_DWELL_SECONDS, EXIT_OVERLAP_THRESHOLD


# Manual test scenarios:
# - Person enters plotter -> ENTER
# - Person stays inside plotter for 2 seconds -> APPROACH_CONFIRMED
# - Person leaves plotter and overlap stays at 0 for 2 seconds -> EXIT
# - Person disappears from the frame for 2 seconds -> EXIT
# - After EXIT, entering plotter again should trigger ENTER again
class ExitJudge:
    def is_exit_candidate(self, plotter_overlap: float, detection_missing: bool) -> tuple[bool, str | None]:
        if detection_missing:
            return True, "person_disappeared"

        if plotter_overlap <= EXIT_OVERLAP_THRESHOLD:
            return True, "plotter_overlap_zero"

        return False, None

    def is_exited(self, exit_duration: float) -> bool:
        return exit_duration >= EXIT_DWELL_SECONDS
