"""
Vigilant — Eye Aspect Ratio (EAR) Calculator
Detects eye closure and drowsiness using the EAR algorithm.

EAR Formula:
    EAR = (||p2 - p6|| + ||p3 - p5||) / (2 * ||p1 - p4||)

Where p1-p6 are the 6 landmarks around each eye:
    p1 = left corner, p4 = right corner (horizontal)
    p2, p3 = upper lid, p5, p6 = lower lid (vertical)

Open eyes → EAR ~ 0.25-0.35
Closed eyes → EAR < 0.15
"""

import numpy as np
from scipy.spatial import distance as dist
import config


def compute_ear(eye_points):
    """
    Compute the Eye Aspect Ratio for a single eye.

    Args:
        eye_points: list of 6 (x, y) tuples representing eye landmarks.
                    Order: [left_corner, upper1, upper2, right_corner, lower1, lower2]

    Returns:
        float: Eye Aspect Ratio value
    """
    p1, p2, p3, p4, p5, p6 = [np.array(p) for p in eye_points]

    # Vertical distances
    vertical_1 = dist.euclidean(p2, p6)
    vertical_2 = dist.euclidean(p3, p5)

    # Horizontal distance
    horizontal = dist.euclidean(p1, p4)

    if horizontal == 0:
        return 0.0

    ear = (vertical_1 + vertical_2) / (2.0 * horizontal)
    return ear


class EARTracker:
    """
    Tracks Eye Aspect Ratio over time and detects drowsiness.

    - Tracks consecutive frames with low EAR
    - Distinguishes blinks from drowsiness
    - Counts total blinks for blink rate analysis
    """

    def __init__(self):
        self.threshold = config.EAR_THRESHOLD
        self.consec_frames_drowsy = config.EAR_CONSEC_FRAMES_DROWSY
        self.consec_frames_blink = config.EAR_CONSEC_FRAMES_BLINK

        self.frame_counter = 0  # Consecutive frames below threshold
        self.blink_count = 0
        self.is_drowsy = False
        self.current_ear = 0.0
        self.ear_history = []  # Rolling window for analysis
        self.history_max_len = 150  # ~5 seconds at 30 FPS

    def update(self, left_eye, right_eye):
        """
        Update EAR tracking with new eye landmark data.

        Args:
            left_eye: list of 6 (x, y) tuples for left eye
            right_eye: list of 6 (x, y) tuples for right eye

        Returns:
            dict with:
                - 'ear': average EAR value
                - 'left_ear': left eye EAR
                - 'right_ear': right eye EAR
                - 'is_drowsy': bool
                - 'consec_frames': frames below threshold
                - 'blink_count': total blinks detected
                - 'eye_closure_score': 0-100 drowsiness contribution
        """
        left_ear = compute_ear(left_eye)
        right_ear = compute_ear(right_eye)
        avg_ear = (left_ear + right_ear) / 2.0
        self.current_ear = avg_ear

        # Maintain history
        self.ear_history.append(avg_ear)
        if len(self.ear_history) > self.history_max_len:
            self.ear_history.pop(0)

        # Check threshold
        if avg_ear < self.threshold:
            self.frame_counter += 1
        else:
            # Was it a blink? (short closure, not extended)
            if self.consec_frames_blink <= self.frame_counter < self.consec_frames_drowsy:
                self.blink_count += 1
            self.frame_counter = 0

        # Determine drowsiness
        self.is_drowsy = self.frame_counter >= self.consec_frames_drowsy

        # Calculate eye closure score (0-100)
        eye_closure_score = self._compute_closure_score()

        return {
            'ear': round(avg_ear, 3),
            'left_ear': round(left_ear, 3),
            'right_ear': round(right_ear, 3),
            'is_drowsy': self.is_drowsy,
            'consec_frames': self.frame_counter,
            'blink_count': self.blink_count,
            'eye_closure_score': eye_closure_score,
        }

    def _compute_closure_score(self):
        """
        Compute an eye closure contribution score (0-100).

        Based on:
        - How far below threshold the EAR is
        - How many consecutive frames eyes have been closed
        """
        if self.current_ear >= self.threshold:
            # Eyes are open — score based on how close to threshold
            margin = self.current_ear - self.threshold
            if margin > 0.1:
                return 0
            return int((1 - margin / 0.1) * 30)  # Max 30 when borderline

        # Eyes below threshold
        ratio = min(self.frame_counter / self.consec_frames_drowsy, 1.0)
        ear_severity = min((self.threshold - self.current_ear) / self.threshold, 1.0)

        score = 30 + (ratio * 50) + (ear_severity * 20)
        return min(int(score), 100)

    def get_blink_rate(self, window_seconds=60):
        """Get blinks per minute estimate."""
        # Simple estimate based on total blinks and history length
        if len(self.ear_history) < 30:  # Need at least 1 second
            return 0
        frames = len(self.ear_history)
        seconds = frames / config.TARGET_FPS
        if seconds == 0:
            return 0
        return self.blink_count * (60.0 / seconds) if seconds > 0 else 0

    def reset(self):
        """Reset all tracking state."""
        self.frame_counter = 0
        self.blink_count = 0
        self.is_drowsy = False
        self.current_ear = 0.0
        self.ear_history.clear()
