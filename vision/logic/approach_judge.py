from config.thresholds import APPROACH_DWELL_SECONDS


class ApproachJudge:
    def update_state(
        self,
        current_state: str,
        is_inside: bool,
        entered_at: float | None,
        now: float,
    ) -> tuple[str, float | None, float, str | None]:
        dwell_time = 0.0
        event: str | None = None

        if not is_inside:
            if current_state == "outside":
                return "outside", None, dwell_time, event

            return current_state, None, dwell_time, event

        if current_state == "outside":
            entered_at = now
            current_state = "inside"
            event = "ENTER"

        if entered_at is None:
            entered_at = now

        if entered_at is not None:
            dwell_time = max(0.0, now - entered_at)

        if current_state == "inside" and dwell_time >= APPROACH_DWELL_SECONDS:
            current_state = "approach_confirmed"
            event = "APPROACH_CONFIRMED"

        return current_state, entered_at, dwell_time, event
