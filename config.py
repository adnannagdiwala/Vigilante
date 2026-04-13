"""
Vigilant — Configuration & Detection Thresholds
All tunable parameters in one place.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ──────────────────────────────────────────────
# Camera Settings
# ──────────────────────────────────────────────
CAMERA_INDEX = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
TARGET_FPS = 30

# ──────────────────────────────────────────────
# Eye Aspect Ratio (EAR)
# ──────────────────────────────────────────────
EAR_THRESHOLD = 0.21          # Below this → eyes considered closed
EAR_CONSEC_FRAMES_BLINK = 3   # Frames for a normal blink
EAR_CONSEC_FRAMES_DROWSY = 15  # Frames to trigger drowsy state

# ──────────────────────────────────────────────
# Mouth Aspect Ratio (MAR) — Yawn Detection
# ──────────────────────────────────────────────
MAR_THRESHOLD = 0.6            # Above this → yawning
YAWN_CONSEC_FRAMES = 15        # Sustained frames to confirm yawn (~0.5s)

# ──────────────────────────────────────────────
# Head Pose
# ──────────────────────────────────────────────
HEAD_PITCH_THRESHOLD = 20.0    # Degrees downward → head droop
HEAD_YAW_THRESHOLD = 30.0      # Degrees left/right → looking away
HEAD_CONSEC_FRAMES = 10        # Sustained frames for head droop

# ──────────────────────────────────────────────
# Multi-Factor Fatigue Scoring Weights
# ──────────────────────────────────────────────
WEIGHT_EYE = 0.45
WEIGHT_YAWN = 0.25
WEIGHT_HEAD = 0.20
WEIGHT_BLINK = 0.10
FATIGUE_EMA_ALPHA = 0.3        # Exponential moving average smoothing

# ──────────────────────────────────────────────
# Alert Levels
# ──────────────────────────────────────────────
ALERT_LEVEL_MILD = 31          # Fatigue score threshold
ALERT_LEVEL_MODERATE = 56
ALERT_LEVEL_SEVERE = 76

ALERT_COOLDOWN_MILD = 30       # Seconds between alerts
ALERT_COOLDOWN_MODERATE = 15
ALERT_COOLDOWN_SEVERE = 60

# Duration (seconds) score must stay above threshold before alert fires
ALERT_SUSTAIN_MILD = 5
ALERT_SUSTAIN_MODERATE = 3
ALERT_SUSTAIN_SEVERE = 2

# ──────────────────────────────────────────────
# SMS Alert (Twilio)
# ──────────────────────────────────────────────
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER", "")
ALERT_TO_NUMBER = os.getenv("ALERT_TO_NUMBER", "")
SMS_RATE_LIMIT_SECONDS = 300   # Max 1 SMS per 5 minutes

# ──────────────────────────────────────────────
# Google Maps API
# ──────────────────────────────────────────────
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
REST_STOP_SEARCH_RADIUS_KM = 20

# ──────────────────────────────────────────────
# Flask
# ──────────────────────────────────────────────
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "vigilant-secret")
FLASK_HOST = "0.0.0.0"
FLASK_PORT = 5000
FLASK_DEBUG = True

# ──────────────────────────────────────────────
# Sound Files
# ──────────────────────────────────────────────
SOUND_DIR = os.path.join(os.path.dirname(__file__), "static", "sounds")
SOUND_BEEP = os.path.join(SOUND_DIR, "beep.wav")
SOUND_ALARM = os.path.join(SOUND_DIR, "alarm.wav")
SOUND_SEVERE = os.path.join(SOUND_DIR, "severe_alarm.wav")
