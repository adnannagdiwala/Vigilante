"""
Vigilant — SMS Alert via Twilio
Sends emergency SMS notifications when severe fatigue is detected.
Rate-limited to prevent spamming.
"""

import time
import config


class SMSAlert:
    """
    Sends SMS alerts via Twilio API.

    - Rate-limited to 1 SMS per configurable interval
    - Gracefully degrades if Twilio is not configured
    """

    def __init__(self):
        self.enabled = bool(
            config.TWILIO_ACCOUNT_SID and
            config.TWILIO_AUTH_TOKEN and
            config.TWILIO_FROM_NUMBER and
            config.ALERT_TO_NUMBER
        )
        self.last_sent_time = 0
        self.rate_limit = config.SMS_RATE_LIMIT_SECONDS
        self.total_sent = 0
        self.client = None

        if self.enabled:
            try:
                from twilio.rest import Client
                self.client = Client(
                    config.TWILIO_ACCOUNT_SID,
                    config.TWILIO_AUTH_TOKEN
                )
            except ImportError:
                self.enabled = False
            except Exception:
                self.enabled = False

    def send_alert(self, fatigue_score, details=""):
        """
        Send an SMS alert if conditions are met.

        Args:
            fatigue_score: current fatigue index (0-100)
            details: additional details to include

        Returns:
            dict with:
                - 'sent': bool
                - 'message': status message
        """
        if not self.enabled:
            return {'sent': False, 'message': 'SMS not configured'}

        # Check rate limit
        now = time.time()
        elapsed = now - self.last_sent_time
        if elapsed < self.rate_limit:
            remaining = int(self.rate_limit - elapsed)
            return {
                'sent': False,
                'message': f'Rate limited. Next SMS in {remaining}s'
            }

        # Compose message
        timestamp = time.strftime("%H:%M:%S")
        body = (
            f"🚨 VIGILANT ALERT 🚨\n"
            f"Driver fatigue detected!\n"
            f"Fatigue Score: {fatigue_score}/100\n"
            f"Time: {timestamp}\n"
            f"{details}"
        )

        try:
            message = self.client.messages.create(
                body=body,
                from_=config.TWILIO_FROM_NUMBER,
                to=config.ALERT_TO_NUMBER,
            )
            self.last_sent_time = now
            self.total_sent += 1
            return {'sent': True, 'message': f'SMS sent (SID: {message.sid})'}
        except Exception as e:
            return {'sent': False, 'message': f'SMS failed: {str(e)}'}

    def get_status(self):
        """Get SMS alert status."""
        return {
            'enabled': self.enabled,
            'total_sent': self.total_sent,
            'can_send': self._can_send(),
        }

    def _can_send(self):
        """Check if we can send an SMS (rate limit check)."""
        if not self.enabled:
            return False
        return (time.time() - self.last_sent_time) >= self.rate_limit
