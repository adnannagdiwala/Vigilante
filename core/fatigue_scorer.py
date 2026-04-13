"""
Vigilant — Multi-Factor Fatigue Scorer
Combines EAR, MAR, Head Pose, and Blink Rate into a single Fatigue Index (0-100).

Uses exponential moving average (EMA) for temporal smoothing to prevent
jittery score changes.
"""

import time
import config


class FatigueScorer:
    """
    Computes a continuous fatigue index (0-100) from multiple detection signals.

    Fatigue Index = weighted combination of:
        - Eye closure score (45%)
        - Yawn score (25%)
        - Head pose score (20%)
        - Blink rate anomaly score (10%)
    """

    # Normal blink rate: 15-20 per minute
    NORMAL_BLINK_RATE_LOW = 10
    NORMAL_BLINK_RATE_HIGH = 25

    def __init__(self):
        self.weight_eye = config.WEIGHT_EYE
        self.weight_yawn = config.WEIGHT_YAWN
        self.weight_head = config.WEIGHT_HEAD
        self.weight_blink = config.WEIGHT_BLINK
        self.alpha = config.FATIGUE_EMA_ALPHA

        self.smoothed_score = 0.0
        self.raw_score = 0.0
        self.history = []
        self.history_max_len = 900  # 30 seconds at 30 FPS
        self.start_time = time.time()

        # Alert level thresholds
        self.level_mild = config.ALERT_LEVEL_MILD
        self.level_moderate = config.ALERT_LEVEL_MODERATE
        self.level_severe = config.ALERT_LEVEL_SEVERE

    def update(self, eye_data, yawn_data, head_data, blink_rate=0):
        """
        Compute the current fatigue index.

        Args:
            eye_data: dict from EARTracker.update()
            yawn_data: dict from MARTracker.update()
            head_data: dict from HeadPoseEstimator.update()
            blink_rate: blinks per minute (float)

        Returns:
            dict with:
                - 'fatigue_index': smoothed 0-100 score
                - 'raw_score': unsmoothed score
                - 'level': 'alert', 'mild', 'moderate', or 'severe'
                - 'level_color': hex color for UI
                - 'components': breakdown of individual scores
        """
        eye_score = eye_data.get('eye_closure_score', 0)
        yawn_score = yawn_data.get('yawn_score', 0)
        head_score = head_data.get('head_score', 0)
        blink_score = self._compute_blink_score(blink_rate)

        # Weighted combination
        self.raw_score = (
            self.weight_eye * eye_score +
            self.weight_yawn * yawn_score +
            self.weight_head * head_score +
            self.weight_blink * blink_score
        )
        self.raw_score = min(max(self.raw_score, 0), 100)

        # Exponential Moving Average smoothing
        self.smoothed_score = (
            self.alpha * self.raw_score +
            (1 - self.alpha) * self.smoothed_score
        )

        # Maintain history
        self.history.append({
            'score': round(self.smoothed_score, 1),
            'timestamp': time.time() - self.start_time,
        })
        if len(self.history) > self.history_max_len:
            self.history.pop(0)

        # Determine alert level
        level, color = self._get_level()

        return {
            'fatigue_index': round(self.smoothed_score, 1),
            'raw_score': round(self.raw_score, 1),
            'level': level,
            'level_color': color,
            'components': {
                'eye': round(eye_score, 1),
                'yawn': round(yawn_score, 1),
                'head': round(head_score, 1),
                'blink': round(blink_score, 1),
            },
        }

    def _compute_blink_score(self, blink_rate):
        """
        Compute blink rate anomaly score (0-100).

        Abnormal blink patterns indicate fatigue:
        - Too few blinks → possible prolonged eye closure
        - Too many blinks → fighting drowsiness
        """
        if blink_rate == 0:
            return 0

        if blink_rate < self.NORMAL_BLINK_RATE_LOW:
            # Very few blinks — might be staring or closing eyes
            deviation = (self.NORMAL_BLINK_RATE_LOW - blink_rate) / self.NORMAL_BLINK_RATE_LOW
            return min(int(deviation * 70), 100)
        elif blink_rate > self.NORMAL_BLINK_RATE_HIGH:
            # Excessive blinking — fighting drowsiness
            deviation = (blink_rate - self.NORMAL_BLINK_RATE_HIGH) / self.NORMAL_BLINK_RATE_HIGH
            return min(int(deviation * 50), 100)

        return 0  # Normal range

    def _get_level(self):
        """Determine fatigue alert level and color."""
        score = self.smoothed_score
        if score >= self.level_severe:
            return 'severe', '#ff1744'
        elif score >= self.level_moderate:
            return 'moderate', '#ff9100'
        elif score >= self.level_mild:
            return 'mild', '#ffd600'
        else:
            return 'alert', '#00e676'

    def get_recent_history(self, points=60):
        """Get recent score history for charting."""
        return self.history[-points:]

    def get_session_stats(self):
        """Get session statistics."""
        if not self.history:
            return {'avg_score': 0, 'max_score': 0, 'duration': 0}

        scores = [h['score'] for h in self.history]
        return {
            'avg_score': round(sum(scores) / len(scores), 1),
            'max_score': round(max(scores), 1),
            'duration': round(time.time() - self.start_time, 1),
        }

    def reset(self):
        """Reset all scoring state."""
        self.smoothed_score = 0.0
        self.raw_score = 0.0
        self.history.clear()
        self.start_time = time.time()
