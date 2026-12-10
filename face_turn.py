"""Detect faces locally and preview or run Palmimo's turn-away behavior."""

import argparse
from collections import deque
from pathlib import Path
from time import monotonic, sleep

import cv2
import numpy as np

from palmimo_sdk import DynamixelDriver, HeadCamera, Palmimo
from palmimo_sdk.shutdown import StopRequest, interrupt_on_signals, park

MODEL_PATH = Path(__file__).resolve().parent / "models" / "face_detection_yunet_2023mar.onnx"
WINDOW = "Palmimo Face Turn"
TURN_LIMIT_SECONDS = 2.0
CAMERA_TIMEOUT_SECONDS = 0.5

MOTION_LABELS = {
    "idle": "STOP",
    "rotate_left": "TURN LEFT",
    "rotate_right": "TURN RIGHT",
}


class FaceTurn:
    """Choose a turn once per encounter and stop after three clear frames."""

    def __init__(self) -> None:
        self.motion = "idle"
        self.face_frames = 0
        self.clear_frames = 0
        self.turn_deadline: float | None = None

    def observe(self, face_x: float | None, now: float) -> None:
        if face_x is None:
            self.face_frames = 0
            self.clear_frames += 1
            if self.clear_frames >= 3:
                self.motion = "idle"
                self.turn_deadline = None
            return

        self.clear_frames = 0
        self.face_frames += 1
        if self.face_frames >= 2 and self.turn_deadline is None:
            self.motion = "rotate_right" if face_x <= 0.5 else "rotate_left"
            self.turn_deadline = now + TURN_LIMIT_SECONDS

    def current_motion(self, now: float) -> str:
        if self.turn_deadline is not None and now >= self.turn_deadline:
            self.motion = "idle"
        return self.motion


def detect_faces(
    detector: cv2.FaceDetectorYN, frame: np.ndarray
) -> tuple[np.ndarray, np.ndarray | None, float | None]:
    height, width = frame.shape[:2]
    if max(width, height) > 320:
        scale = 320 / max(width, height)
        frame = cv2.resize(
            frame,
            (max(1, round(width * scale)), max(1, round(height * scale))),
            interpolation=cv2.INTER_AREA,
        )

    height, width = frame.shape[:2]
    detector.setInputSize((width, height))
    _, faces = detector.detect(frame)
    if faces is None or len(faces) == 0:
        return frame, faces, None

    largest = max(faces, key=lambda face: face[2] * face[3])
    face_x = float(largest[0] + largest[2] / 2) / width
    return frame, faces, face_x


def preview(detector: cv2.FaceDetectorYN, source: int | str, *, headless: bool) -> None:
    capture = cv2.VideoCapture(source)
    if not capture.isOpened():
        capture.release()
        raise RuntimeError(f"Could not open camera or video {source!r}.")

    video = isinstance(source, str)
    fps = capture.get(cv2.CAP_PROP_FPS) if video else 0.0
    frame_number = 0
    decision = FaceTurn()
    previous = ""
    try:
        while True:
            start = monotonic()
            ok, frame = capture.read()
            if not ok:
                if not video or frame_number == 0:
                    raise RuntimeError(f"Could not read a frame from {source!r}.")
                break

            now = frame_number / fps if fps > 0 else monotonic()
            frame_number += 1
            image, faces, face_x = detect_faces(detector, frame)
            decision.observe(face_x, now)
            motion = decision.current_motion(now)
            label = MOTION_LABELS[motion]
            if motion != previous:
                print(f"{label} (frame {frame_number})", flush=True)
                previous = motion

            if headless:
                continue
            if faces is not None:
                for face in faces:
                    x, y, width, height = map(int, face[:4])
                    cv2.rectangle(image, (x, y), (x + width, y + height), (0, 255, 0), 2)
            cv2.putText(image, label, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            cv2.imshow(WINDOW, image)
            delay = max(1, round((1 / fps - (monotonic() - start)) * 1000)) if fps > 0 else 1
            if (cv2.waitKey(delay) & 0xFF) in (ord("q"), 27):
                break
    finally:
        capture.release()
        if not headless:
            cv2.destroyAllWindows()


def run_on_palmimo(detector: cv2.FaceDetectorYN, *, live: bool) -> None:
    camera = HeadCamera()
    robot = Palmimo(camera=camera, driver=DynamixelDriver() if live else None)
    frames: deque[tuple[np.ndarray, float]] = deque(maxlen=1)
    camera.add_consumer(lambda frame, timestamp: frames.append((frame, timestamp)))
    decision = FaceTurn()
    previous = ""
    park_legs = False

    with interrupt_on_signals(StopRequest()):
        try:
            robot.connect()
            camera.start_drain()
            frame_deadline = monotonic() + 2
            while monotonic() < frame_deadline:
                if frames:
                    frame, timestamp = frames.popleft()
                    _, _, face_x = detect_faces(detector, frame)
                    now = monotonic()
                    if now - timestamp <= CAMERA_TIMEOUT_SECONDS:
                        decision.observe(face_x, now)
                        frame_deadline = timestamp + CAMERA_TIMEOUT_SECONDS

                now = monotonic()
                if now >= frame_deadline:
                    break
                motion = decision.current_motion(now)
                if motion != previous:
                    print(MOTION_LABELS[motion], flush=True)
                    if live:
                        robot.set_motion(motion)
                    previous = motion
                if live:
                    robot.run(steps=3)
                    if motion != "idle" and robot.motion == "idle":
                        raise RuntimeError("Palmimo halted the turn. Check the robot logs.")
                else:
                    sleep(0.02)

            print("Camera frames timed out. Stopping.", flush=True)
            if live:
                robot.stop()
            park_legs = True
        except KeyboardInterrupt:
            print("Stopping face turn.", flush=True)
            park_legs = True
        finally:
            park(robot, legs=park_legs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--camera", type=int, default=0, help="Webcam index (default: 0)")
    source.add_argument("--video", type=Path, help="Preview a prerecorded video")
    source.add_argument("--head-camera", action="store_true", help="Use Palmimo's head camera")
    parser.add_argument("--headless", action="store_true", help="Print decisions without a window")
    parser.add_argument("--live", action="store_true", help="Enable servo motion on Palmimo")
    args = parser.parse_args()
    if args.live and not args.head_camera:
        parser.error("--live requires --head-camera.")

    try:
        detector = cv2.FaceDetectorYN.create(str(MODEL_PATH), "", (320, 320), 0.8)
        if args.head_camera:
            run_on_palmimo(detector, live=args.live)
        else:
            preview(detector, str(args.video) if args.video else args.camera, headless=args.headless)
    except (RuntimeError, cv2.error) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
