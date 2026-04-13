"""
Vigilant — Alert Manager
Orchestrates escalating alerts based on fatigue score levels.
Manages cooldowns and transitions between alert levels.
"""

import time
import config
from alerts.audio_alert import AudioAlert
from alerts.sms_alert import SMSAlert


class AlertManager:
    """
    Manages the alert escalation system.

    Alert Levels:
        Level 0: Alert (no fatigue) → no action
        Level 1: Mild (score 31-55) → short beep
        Level 2: Moderate (score 56-75) → alarm loop
        Level 3: Severe (score 76+) → alarm + SMS

    Each level has:
        - A sustain duration (score must stay above threshold for X seconds)
        - A cooldown period (minimum time between repeated alerts)
    """

    def __init__(self):
        self.audio = AudioAlert()
        self.sms = SMSAlert()

        self.current_level = 0
        self.alert_log = []
        self.alert_log_max = 100

        # Track how long score has been at each level
        self._level_start_times = {1: 0, 2: 0, 3: 0}
        self._level_sustained = {1: False, 2: False, 3: False}
        self._last_alert_times = {1: 0, 2: 0, 3: 0}

        # Thresholds
        self.thresholds = {
            1: config.ALERT_LEVEL_MILD,
            2: config.ALERT_LEVEL_MODERATE,
            3: config.ALERT_LEVEL_SEVERE,
        }
        self.sustain_durations = {
            1: config.ALERT_SUSTAIN_MILD,
            2: config.ALERT_SUSTAIN_MODERATE,
            3: config.ALERT_SUSTAIN_SEVERE,
        }
        self.cooldowns = {
            1: config.ALERT_COOLDOWN_MILD,
            2: config.ALERT_COOLDOWN_MODERATE,
            3: config.ALERT_COOLDOWN_SEVERE,
        }

    def update(self, fatigue_data):
        """
        Process fatigue data and trigger alerts as needed.

        Args:
            fatigue_data: dict from FatigueScorer.update()

        Returns:
            dict with:
                - 'current_level': int (0-3)
                - 'alert_triggered': bool
                - 'alert_type': str description
                - 'total_alerts': int
        """
        score = fatigue_data['fatigue_index']
        now = time.time()
        alert_triggered = False
        alert_type = "none"

        # Determine which level the score corresponds to
        target_level = 0
        if score >= self.thresholds[3]:
            target_level = 3
        elif score >= self.thresholds[2]:
            target_level = 2
        elif score >= self.thresholds[1]:
            target_level = 1

        # Update sustain timers
        for level in [1, 2, 3]:
            if score >= self.thresholds[level]:
                if self._level_start_times[level] == 0:
                    self._level_start_times[level] = now
                elapsed = now - self._level_start_times[level]
                self._level_sustained[level] = elapsed >= self.sustain_durations[level]
            else:
                self._level_start_times[level] = 0
                self._level_sustained[level] = False

        # Trigger alert for the highest sustained level
        if target_level >= 3 and self._level_sustained[3]:
            if self._can_alert(3, now):
                self._trigger_severe(fatigue_data, now)
                alert_triggered = True
                alert_type = "severe"
        elif target_level >= 2 and self._level_sustained[2]:
            if self._can_alert(2, now):
                self._trigger_moderate(now)
                alert_triggered = True
                alert_type = "moderate"
        elif target_level >= 1 and self._level_sustained[1]:
            if self._can_alert(1, now):
                self._trigger_mild(now)
                alert_triggered = True
                alert_type = "mild"
        elif target_level == 0:
            # Score is normal — stop any playing alerts
            if self.current_level > 0:
                self.audio.stop()
            self.current_level = 0

        # Update current level
        if alert_triggered:
            self.current_level = target_level

        return {
            'current_level': self.current_level,
            'alert_triggered': alert_triggered,
            'alert_type': alert_type,
            'total_alerts': len(self.alert_log),
        }

    def _can_alert(self, level, now):
        """Check if enough time has passed since last alert at this level."""
        return (now - self._last_alert_times[level]) >= self.cooldowns[level]

    def _trigger_mild(self, now):
        """Trigger Level 1: short beep."""
        self.audio.stop()
        self.audio.play_beep()
        self._last_alert_times[1] = now
        self._log_alert("mild", "Short beep alert")

    def _trigger_moderate(self, now):
        """Trigger Level 2: alarm loop."""
        self.audio.stop()
        self.audio.play_alarm()
        self._last_alert_times[2] = now
        self._log_alert("moderate", "Alarm triggered")

    def _trigger_severe(self, fatigue_data, now):
        """Trigger Level 3: severe alarm + SMS."""
        self.audio.stop()
        self.audio.play_severe_alarm()
        self._last_alert_times[3] = now

        # Attempt SMS
        sms_result = self.sms.send_alert(
            fatigue_data['fatigue_index'],
            details=f"Components: {fatigue_data.get('components', {})}"
        )
        self._log_alert("severe", f"Severe alarm + SMS: {sms_result['message']}")

    def _log_alert(self, level, message):
        """Add alert to log."""
        entry = {
            'timestamp': time.strftime("%H:%M:%S"),
            'level': level,
            'message': message,
        }
        self.alert_log.append(entry)
        if len(self.alert_log) > self.alert_log_max:
            self.alert_log.pop(0)

    def get_alert_log(self, count=20):
        """Get recent alert log entries."""
        return list(reversed(self.alert_log[-count:]))

    def dismiss(self):
        """Dismiss current alert (user acknowledged)."""
        self.audio.stop()
        self.current_level = 0

    def cleanup(self):
        """Clean up resources."""
        self.audio.cleanup()
