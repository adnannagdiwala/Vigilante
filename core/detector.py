"""
Vigilant — Face Detection & Landmark Extraction
Uses MediaPipe FaceLandmarker Tasks API (478 landmarks) for precise facial feature tracking.

Updated for MediaPipe 0.10.33+ which uses the new Tasks API
instead of the deprecated mp.solutions interface.
"""

import os
import cv2
import numpy as np
import mediapipe as mp


# Resolve model path
_MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "models", "face_landmarker.task"
)


class FaceDetector:
    """Detects faces and extracts facial landmarks using MediaPipe FaceLandmarker."""

    # MediaPipe Face Mesh landmark indices
    # Left eye contour points (6 points for EAR)
    LEFT_EYE = [33, 160, 158, 133, 153, 144]
    # Right eye contour points (6 points for EAR)
    RIGHT_EYE = [362, 385, 387, 263, 373, 380]

    # Mouth landmarks (8 points for MAR)
    MOUTH_OUTER = [61, 291, 39, 181, 0, 17, 269, 405]

    # Inner mouth for better yawn detection
    MOUTH_INNER = [78, 308, 82, 87, 13, 14, 312, 317]

    # Head pose estimation reference points
    HEAD_POSE_POINTS = [1, 152, 33, 263, 61, 291]

    # 3D model points for head pose estimation (generic face model)
    MODEL_POINTS_3D = np.array([
        (0.0, 0.0, 0.0),          # Nose tip
        (0.0, -330.0, -65.0),     # Chin
        (-225.0, 170.0, -135.0),  # Left eye left corner
        (225.0, 170.0, -135.0),   # Right eye right corner
        (-150.0, -150.0, -125.0), # Left mouth corner
        (150.0, -150.0, -125.0)   # Right mouth corner
    ], dtype=np.float64)

    def __init__(self, model_path=None):
        if model_path is None:
            model_path = _MODEL_PATH

        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Face landmarker model not found at: {model_path}\n"
                "Download it from: https://storage.googleapis.com/mediapipe-models/"
                "face_landmarker/face_landmarker/float16/1/face_landmarker.task\n"
                "Place it in the 'models/' directory."
            )

        # New Tasks API setup
        BaseOptions = mp.tasks.BaseOptions
        FaceLandmarker = mp.tasks.vision.FaceLandmarker
        FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
        VisionRunningMode = mp.tasks.vision.RunningMode

        options = FaceLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=VisionRunningMode.VIDEO,
            num_faces=1,
            min_face_detection_confidence=0.5,
            min_face_presence_confidence=0.5,
            min_tracking_confidence=0.5,
            output_face_blendshapes=False,
            output_facial_transformation_matrixes=False,
        )

        self.landmarker = FaceLandmarker.create_from_options(options)
        self._frame_timestamp_ms = 0

    def process_frame(self, frame):
        """
        Process a frame and extract facial landmarks.

        Args:
            frame: BGR image from OpenCV

        Returns:
            dict with keys:
                - 'detected': bool
                - 'landmarks': list of (x, y) pixel coordinates (478 points)
                - 'left_eye': list of 6 (x, y) coords
                - 'right_eye': list of 6 (x, y) coords
                - 'mouth_outer': list of 8 (x, y) coords
                - 'mouth_inner': list of 8 (x, y) coords
                - 'head_pose_points': list of 6 (x, y) coords
                - 'head_pose_points_3d': list of 6 (x, y, z) coords
        """
        h, w, _ = frame.shape

        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Create MediaPipe Image
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        # Increment timestamp (must be monotonically increasing for VIDEO mode)
        self._frame_timestamp_ms += 33  # ~30 FPS

        # Detect face landmarks
        result = self.landmarker.detect_for_video(mp_image, self._frame_timestamp_ms)

        data = {
            'detected': False,
            'landmarks': [],
            'left_eye': [],
            'right_eye': [],
            'mouth_outer': [],
            'mouth_inner': [],
            'head_pose_points': [],
            'head_pose_points_3d': [],
        }

        if not result.face_landmarks:
            return data

        face_landmarks = result.face_landmarks[0]
        data['detected'] = True

        # Extract all landmarks as pixel coordinates
        all_landmarks = []
        for lm in face_landmarks:
            x = int(lm.x * w)
            y = int(lm.y * h)
            all_landmarks.append((x, y))
        data['landmarks'] = all_landmarks

        # Extract specific feature groups
        data['left_eye'] = [all_landmarks[i] for i in self.LEFT_EYE]
        data['right_eye'] = [all_landmarks[i] for i in self.RIGHT_EYE]
        data['mouth_outer'] = [all_landmarks[i] for i in self.MOUTH_OUTER]
        data['mouth_inner'] = [all_landmarks[i] for i in self.MOUTH_INNER]
        data['head_pose_points'] = [all_landmarks[i] for i in self.HEAD_POSE_POINTS]

        # 3D landmarks for head pose
        data['head_pose_points_3d'] = [
            (lm.x * w, lm.y * h, lm.z * 3000)
            for i, lm in enumerate(face_landmarks)
            if i in self.HEAD_POSE_POINTS
        ]

        return data

    def draw_landmarks(self, frame, face_data):
        """Draw facial landmarks and status overlays on the frame."""
        if not face_data['detected']:
            cv2.putText(frame, "NO FACE DETECTED", (30, 50),
                        cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
            return frame

        # Draw eye contours
        for eye_points in [face_data['left_eye'], face_data['right_eye']]:
            pts = np.array(eye_points, dtype=np.int32)
            cv2.polylines(frame, [pts], True, (0, 255, 128), 1, cv2.LINE_AA)

        # Draw mouth contours
        mouth_pts = np.array(face_data['mouth_outer'], dtype=np.int32)
        cv2.polylines(frame, [mouth_pts], True, (255, 128, 0), 1, cv2.LINE_AA)

        inner_pts = np.array(face_data['mouth_inner'], dtype=np.int32)
        cv2.polylines(frame, [inner_pts], True, (255, 128, 0), 1, cv2.LINE_AA)

        return frame

    def close(self):
        """Release MediaPipe resources."""
        if self.landmarker:
            self.landmarker.close()
