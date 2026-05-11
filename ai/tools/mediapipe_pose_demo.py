# Standalone utility:
# Manual MediaPipe camera demo. Not imported by the current runtime pipeline.

import cv2
import mediapipe as mp


CAMERA_INDEX = 0
WINDOW_NAME = "MediaPipe Pose Demo"

mp_pose = mp.solutions.pose
mp_drawing = mp.solutions.drawing_utils


def draw_joint_info(frame, landmarks, width: int, height: int) -> None:
    joint_map = {
        "L_SHOULDER": mp_pose.PoseLandmark.LEFT_SHOULDER,
        "R_SHOULDER": mp_pose.PoseLandmark.RIGHT_SHOULDER,
        "L_ELBOW": mp_pose.PoseLandmark.LEFT_ELBOW,
        "R_ELBOW": mp_pose.PoseLandmark.RIGHT_ELBOW,
        "L_WRIST": mp_pose.PoseLandmark.LEFT_WRIST,
        "R_WRIST": mp_pose.PoseLandmark.RIGHT_WRIST,
    }

    y_offset = 30
    for name, joint in joint_map.items():
        landmark = landmarks.landmark[joint]
        x = int(landmark.x * width)
        y = int(landmark.y * height)

        # 주요 관절 좌표를 화면 왼쪽 위에 표시해 손목이 잘 잡히는지 바로 확인합니다.
        text = f"{name}: ({x}, {y})"
        cv2.putText(
            frame,
            text,
            (20, y_offset),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2,
        )
        y_offset += 25

    left_wrist = landmarks.landmark[mp_pose.PoseLandmark.LEFT_WRIST]
    right_wrist = landmarks.landmark[mp_pose.PoseLandmark.RIGHT_WRIST]
    print(
        {
            "left_wrist": (round(left_wrist.x, 4), round(left_wrist.y, 4)),
            "right_wrist": (round(right_wrist.x, 4), round(right_wrist.y, 4)),
        }
    )


def main() -> None:
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("웹캠을 열지 못했습니다. 카메라 연결 상태와 권한 설정을 확인해 주세요.")
        return

    # model_complexity=0은 노트북에서 가볍게 테스트하기 위한 경량 설정입니다.
    pose = mp_pose.Pose(
        static_image_mode=False,
        model_complexity=0,
        smooth_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("웹캠 프레임을 읽지 못했습니다. 카메라 상태를 확인해 주세요.")
                break

            height, width, _ = frame.shape

            # MediaPipe Pose는 RGB 입력을 기대하므로 OpenCV의 BGR 프레임을 변환합니다.
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = pose.process(rgb_frame)

            if results.pose_landmarks:
                # skeleton을 그려서 포즈 랜드마크가 잘 추정되는지 바로 확인합니다.
                mp_drawing.draw_landmarks(
                    frame,
                    results.pose_landmarks,
                    mp_pose.POSE_CONNECTIONS,
                )
                draw_joint_info(frame, results.pose_landmarks, width, height)
            else:
                cv2.putText(
                    frame,
                    "No pose detected",
                    (20, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 0, 255),
                    2,
                )

            cv2.imshow(WINDOW_NAME, frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        pose.close()
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
