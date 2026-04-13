"""
Vigilant — Mouth Aspect Ratio (MAR) Calculator
Detects yawning by analyzing mouth opening.

MAR Formula (similar to EAR):
    MAR = (||p2 - p8|| + ||p3 - p7|| + ||p4 - p6||) / (2 * ||p1 - p5||)

High MAR → mouth wide open (yawning)
Low MAR → mouth closed
"""

import numpy as np
from scipy.spatial import distance as dist
import config


def compute_mar(mouth_points):
    """
    Compute the Mouth Aspect Ratio.

    Args:
        mouth_points: list of 8 (x, y) tuples for mouth landmarks.
                      Order: [left_corner, right_corner, upper1, lower1,
                              top_center, bottom_center, upper2, lower2]

    Returns:
        float: Mouth Aspect Ratio value
    """
    p1, p2, p3, p4, p5, p6, p7, p8 = [np.array(p) for p in mouth_points]

    # Vertical distances (mouth opening height)
    vertical_1 = dist.euclidean(p3, p8)  # Upper to lower (left side)
    vertical_2 = dist.euclidean(p5, p6)  # Top center to bottom center
    vertical_3 = dist.euclidean(p7, p4)  # Upper to lower (right side)

    # Horizontal distance (mouth width)
    horizontal = dist.euclidean(p1, p2)

    if horizontal == 0:
        return 0.0

    mar = (vertical_1 + vertical_2 + vertical_3) / (2.0 * horizontal)
    return mar


class MARTracker:
    """
    Tracks Mouth Aspect Ratio over time and detects yawning.

    - Distinguishes yawning from speaking (sustained opening)
    - Counts total yawns
    - Outputs yawn contribution to fatigue score
    """

    def __init__(self):
        self.threshold = config.MAR_THRESHOLD
        self.consec_frames_yawn = config.YAWN_CONSEC_FRAMES

        self.frame_counter = 0
        self.yawn_count = 0
        self.is_yawning = False
        self.current_mar = 0.0
        self._yawn_in_progress = False
        self.mar_history = []
        self.history_max_len = 150

    def update(self, mouth_outer, mouth_inner):
        """
        Update MAR tracking with new mouth landmark data.

        Args:
            mouth_outer: list of 8 (x, y) tuples for outer mouth
            mouth_inner: list of 8 (x, y) tuples for inner mouth

        Returns:
            dict with:
                - 'mar': MAR value
                - 'is_yawning': bool
                - 'consec_frames': frames above threshold
                - 'yawn_count': total yawns detected
                - 'yawn_score': 0-100 yawning contribution
        """
        # Use inner mouth for more accurate yawn detection
        mar_outer = compute_mar(mouth_outer)
        mar_inner = compute_mar(mouth_inner)
        # Blend both — inner mouth is more reliable for yawns
        mar = 0.4 * mar_outer + 0.6 * mar_inner
        self.current_mar = mar

        # Maintain history
        self.mar_history.append(mar)
        if len(self.mar_history) > self.history_max_len:
            self.mar_history.pop(0)

        # Check threshold
        if mar > self.threshold:
            self.frame_counter += 1
        else:
            # If sustained opening just ended, count as yawn
            if self._yawn_in_progress and self.frame_counter >= self.consec_frames_yawn:
                self.yawn_count += 1
            self.frame_counter = 0
            self._yawn_in_progress = False

        # Mark yawn in progress when sustained
        if self.frame_counter >= self.consec_frames_yawn:
            self.is_yawning = True
            self._yawn_in_progress = True
        else:
            self.is_yawning = False

        yawn_score = self._compute_yawn_score()

        return {
            'mar': round(mar, 3),
            'is_yawning': self.is_yawning,
            'consec_frames': self.frame_counter,
            'yawn_count': self.yawn_count,
            'yawn_score': yawn_score,
        }

    def _compute_yawn_score(self):
        """
        Compute yawn contribution score (0-100).

        Based on:
        - Current MAR value
        - Duration of yawning
        - Recent yawn frequency
        """
        if self.current_mar <= self.threshold * 0.5:
            return 0

        score = 0

        # Currently yawning
        if self.is_yawning:
            duration_ratio = min(self.frame_counter / (self.consec_frames_yawn * 2), 1.0)
            mar_severity = min((self.current_mar - self.threshold) / self.threshold, 1.0)
            score = 50 + (duration_ratio * 30) + (mar_severity * 20)
        elif self.current_mar > self.threshold:
            # Mouth open but not yet sustained
            score = int((self.current_mar / self.threshold - 1.0) * 40)
        elif self.yawn_count > 0:
            # Recent yawns contribute residual fatigue
            recent_yawns = min(self.yawn_count, 5)
            score = recent_yawns * 8

        return min(int(score), 100)

    def reset(self):
        """Reset all tracking state."""
        self.frame_counter = 0
        self.yawn_count = 0
        self.is_yawning = False
        self.current_mar = 0.0
        self._yawn_in_progress = False
        self.mar_history.clear()
