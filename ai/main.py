import cv2

from pipeline.pipeline import AIPipeline
from utils.logger import log


CAMERA_INDEX = 0


def main() -> None:
    log("AI 웹캠 테스트를 시작합니다.")
    log("종료하려면 영상 창에서 q 키를 누르세요.")

    pipeline = AIPipeline()
    cap = cv2.VideoCapture(CAMERA_INDEX)

    if not cap.isOpened():
        log("웹캠을 열지 못했습니다. 카메라 연결 상태와 권한 설정을 확인해 주세요.")
        return

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                log("웹캠 프레임을 읽지 못했습니다. 카메라 상태를 확인해 주세요.")
                break

            result = pipeline.process_frame(frame)

            cv2.imshow("YOLO + MediaPipe Pose", result["frame"])

            if cv2.waitKey(1) & 0xFF == ord("q"):
                log("q 입력이 감지되어 웹캠 테스트를 종료합니다.")
                break
    finally:
        pipeline.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
