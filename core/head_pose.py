"""
Vigilant — Head Pose Estimation
Estimates head orientation (pitch, yaw, roll) to detect head drooping or looking away.

Uses cv2.solvePnP with a generic 3D face model and MediaPipe 2D landmarks
to compute Euler angles of the head.
"""

import cv2
import numpy as np
import config


class HeadPoseEstimator:
    """
    Estimates head pose (pitch, yaw, roll) from facial landmarks.

    - Pitch > threshold → head drooping (nodding off)
    - Yaw > threshold → looking away from road
    """

    # 3D model points (generic face model)
    MODEL_POINTS = np.array([
        (0.0, 0.0, 0.0),          # Nose tip
        (0.0, -330.0, -65.0),     # Chin
        (-225.0, 170.0, -135.0),  # Left eye left corner
        (225.0, 170.0, -135.0),   # Right eye right corner
        (-150.0, -150.0, -125.0), # Left mouth corner
        (150.0, -150.0, -125.0)   # Right mouth corner
    ], dtype=np.float64)

    def __init__(self):
        self.pitch_threshold = config.HEAD_PITCH_THRESHOLD
        self.yaw_threshold = config.HEAD_YAW_THRESHOLD
        self.consec_frames = config.HEAD_CONSEC_FRAMES

        self.frame_counter = 0
        self.is_head_drooping = False
        self.is_looking_away = False
        self.current_pitch = 0.0
        self.current_yaw = 0.0
        self.current_roll = 0.0
        self.frame_size = (config.FRAME_WIDTH, config.FRAME_HEIGHT)

    def update(self, head_pose_points, frame_shape):
        """
        Estimate head pose from 6 facial landmark points.

        Args:
            head_pose_points: list of 6 (x, y) tuples
                [nose_tip, chin, left_eye, right_eye, left_mouth, right_mouth]
            frame_shape: (height, width, channels) of the frame

        Returns:
            dict with:
                - 'pitch': float (degrees, positive = looking down)
                - 'yaw': float (degrees, positive = looking right)
                - 'roll': float (degrees)
                - 'is_head_drooping': bool
                - 'is_looking_away': bool
                - 'head_score': 0-100 head pose contribution
        """
        h, w = frame_shape[:2]

        # Camera internals (approximate)
        focal_length = w
        center = (w / 2, h / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)

        dist_coeffs = np.zeros((4, 1))  # No lens distortion

        # 2D image points
        image_points = np.array(head_pose_points, dtype=np.float64)

        # Solve PnP
        success, rotation_vector, translation_vector = cv2.solvePnP(
            self.MODEL_POINTS,
            image_points,
            camera_matrix,
            dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE
        )

        if not success:
            return self._empty_result()

        # Convert rotation vector to rotation matrix, then to Euler angles
        rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
        angles = self._rotation_matrix_to_euler(rotation_matrix)

        self.current_pitch = angles[0]
        self.current_yaw = angles[1]
        self.current_roll = angles[2]

        # Check head drooping (pitch) and looking away (yaw)
        head_down = self.current_pitch > self.pitch_threshold
        looking_away = abs(self.current_yaw) > self.yaw_threshold

        if head_down or looking_away:
            self.frame_counter += 1
        else:
            self.frame_counter = 0

        self.is_head_drooping = head_down and self.frame_counter >= self.consec_frames
        self.is_looking_away = looking_away and self.frame_counter >= self.consec_frames

        head_score = self._compute_head_score()

        return {
            'pitch': round(self.current_pitch, 1),
            'yaw': round(self.current_yaw, 1),
            'roll': round(self.current_roll, 1),
            'is_head_drooping': self.is_head_drooping,
            'is_looking_away': self.is_looking_away,
            'consec_frames': self.frame_counter,
            'head_score': head_score,
        }

    def _rotation_matrix_to_euler(self, R):
        """
        Convert a rotation matrix to Euler angles (pitch, yaw, roll) in degrees.
        """
        sy = np.sqrt(R[0, 0] ** 2 + R[1, 0] ** 2)

        if sy > 1e-6:
            pitch = np.degrees(np.arctan2(R[2, 1], R[2, 2]))
            yaw = np.degrees(np.arctan2(-R[2, 0], sy))
            roll = np.degrees(np.arctan2(R[1, 0], R[0, 0]))
        else:
            pitch = np.degrees(np.arctan2(-R[1, 2], R[1, 1]))
            yaw = np.degrees(np.arctan2(-R[2, 0], sy))
            roll = 0

        return pitch, yaw, roll

    def _compute_head_score(self):
        """Compute head pose contribution score (0-100)."""
        score = 0

        # Pitch contribution (head drooping)
        if self.current_pitch > self.pitch_threshold:
            pitch_severity = min(
                (self.current_pitch - self.pitch_threshold) / self.pitch_threshold, 1.0
            )
            duration_factor = min(self.frame_counter / self.consec_frames, 1.0)
            score += (pitch_severity * 40 + duration_factor * 30)
        elif self.current_pitch > self.pitch_threshold * 0.5:
            # Mild head tilt
            score += 15

        # Yaw contribution (looking away)
        if abs(self.current_yaw) > self.yaw_threshold:
            yaw_severity = min(
                (abs(self.current_yaw) - self.yaw_threshold) / self.yaw_threshold, 1.0
            )
            score += yaw_severity * 30

        return min(int(score), 100)

    def _empty_result(self):
        """Return empty result when pose estimation fails."""
        return {
            'pitch': 0.0,
            'yaw': 0.0,
            'roll': 0.0,
            'is_head_drooping': False,
            'is_looking_away': False,
            'consec_frames': 0,
            'head_score': 0,
        }

    def draw_pose_axes(self, frame, head_pose_points, length=50):
        """Draw head pose axes on the frame for visualization."""
        h, w = frame.shape[:2]
        focal_length = w
        center = (w / 2, h / 2)
        camera_matrix = np.array([
            [focal_length, 0, center[0]],
            [0, focal_length, center[1]],
            [0, 0, 1]
        ], dtype=np.float64)
        dist_coeffs = np.zeros((4, 1))
        image_points = np.array(head_pose_points, dtype=np.float64)

        success, rvec, tvec = cv2.solvePnP(
            self.MODEL_POINTS, image_points, camera_matrix, dist_coeffs,
            flags=cv2.SOLVEPNP_ITERATIVE
        )

        if success:
            nose_tip = tuple(map(int, head_pose_points[0]))
            axes_3d = np.float64([
                [length, 0, 0],   # X axis (red)
                [0, length, 0],   # Y axis (green)
                [0, 0, -length],  # Z axis (blue, pointing forward)
            ])
            axes_2d, _ = cv2.projectPoints(axes_3d, rvec, tvec, camera_matrix, dist_coeffs)

            cv2.line(frame, nose_tip, tuple(map(int, axes_2d[0].ravel())), (0, 0, 255), 2)
            cv2.line(frame, nose_tip, tuple(map(int, axes_2d[1].ravel())), (0, 255, 0), 2)
            cv2.line(frame, nose_tip, tuple(map(int, axes_2d[2].ravel())), (255, 0, 0), 2)

        return frame

    def reset(self):
        """Reset all tracking state."""
        self.frame_counter = 0
        self.is_head_drooping = False
        self.is_looking_away = False
        self.current_pitch = 0.0
        self.current_yaw = 0.0
        self.current_roll = 0.0
