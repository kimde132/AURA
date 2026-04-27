# main.py

from pipeline.pipeline import AIPipeline
from utils.logger import log


def main() -> None:
    log("AI 시스템 시작")

    pipeline = AIPipeline()

    # 현재는 테스트용 더미 frame
    fake_frame = "dummy_frame"

    results = pipeline.run(fake_frame)

    log("최종 결과 출력")
    for result in results:
        print(
            {
                "event_type": result.event_type,
                "person_id": result.person_id,
                "analysis_scope": result.analysis_scope,
                "message": result.message,
            }
        )


if __name__ == "__main__":
    main()