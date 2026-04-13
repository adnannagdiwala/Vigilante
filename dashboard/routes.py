"""
Vigilant — Flask Dashboard Routes & SocketIO Events
Handles HTTP routes and real-time WebSocket communication.
"""

import time
import cv2
import numpy as np
from flask import Blueprint, render_template, Response, jsonify, request
from flask_socketio import SocketIO

from core.video_stream import VideoStream
from core.detector import FaceDetector
from core.ear_calculator import EARTracker
from core.mar_calculator import MARTracker
from core.head_pose import HeadPoseEstimator
from core.fatigue_scorer import FatigueScorer
from alerts.alert_manager import AlertManager
from gps.rest_stop_finder import RestStopFinder

import config

# Blueprint for routes
dashboard_bp = Blueprint('dashboard', __name__)

# Global instances (initialized in init_app)
video_stream = None
face_detector = None
ear_tracker = None
mar_tracker = None
head_pose_estimator = None
fatigue_scorer = None
alert_manager = None
rest_stop_finder = None
socketio_instance = None

# Monitoring state
monitoring_active = False
processing_thread = None


def _preload_face_detector():
    """Background thread to pre-load the heavy FaceDetector model on startup."""
    global face_detector
    try:
        face_detector = FaceDetector()
        print("✅ FaceDetector model pre-loaded successfully")
    except Exception as e:
        print(f"⚠️ FaceDetector pre-load failed (will retry on start): {e}")
        face_detector = None


def init_app(socketio):
    """Initialize components. FaceDetector is pre-loaded in a background thread."""
    global ear_tracker, mar_tracker
    global head_pose_estimator, fatigue_scorer, alert_manager
    global rest_stop_finder, socketio_instance

    ear_tracker = EARTracker()
    mar_tracker = MARTracker()
    head_pose_estimator = HeadPoseEstimator()
    fatigue_scorer = FatigueScorer()
    alert_manager = AlertManager()
    rest_stop_finder = RestStopFinder()
    socketio_instance = socketio

    # Pre-load FaceDetector model in background so it's ready when user clicks Start
    import threading
    threading.Thread(target=_preload_face_detector, daemon=True).start()


def _process_frames():
    """Main processing loop — runs in background thread via SocketIO."""
    global monitoring_active, video_stream

    while monitoring_active:
        frame = video_stream.read()
        if frame is None:
            time.sleep(0.01)
            continue

        try:
            _process_single_frame(frame)
        except Exception as e:
            import traceback
            traceback.print_exc()
            # Don't crash the thread — keep processing
            time.sleep(0.1)


def _process_single_frame(frame):
    """Process a single frame through the detection pipeline."""

    # 1. Detect face & extract landmarks
    face_data = face_detector.process_frame(frame)

    if face_data['detected']:
        # 2. Compute EAR
        eye_data = ear_tracker.update(
            face_data['left_eye'],
            face_data['right_eye']
        )

        # 3. Compute MAR
        yawn_data = mar_tracker.update(
            face_data['mouth_outer'],
            face_data['mouth_inner']
        )

        # 4. Estimate head pose
        head_data = head_pose_estimator.update(
            face_data['head_pose_points'],
            frame.shape
        )

        # 5. Compute fatigue score
        blink_rate = ear_tracker.get_blink_rate()
        fatigue_data = fatigue_scorer.update(
            eye_data, yawn_data, head_data, blink_rate
        )

        # 6. Process alerts
        alert_data = alert_manager.update(fatigue_data)

        # 7. Draw overlays on frame
        display_frame = frame.copy()
        display_frame = face_detector.draw_landmarks(display_frame, face_data)
        display_frame = _draw_status_overlay(
            display_frame, eye_data, yawn_data, head_data, fatigue_data
        )

        # Draw head pose axes
        if face_data['head_pose_points']:
            display_frame = head_pose_estimator.draw_pose_axes(
                display_frame, face_data['head_pose_points']
            )

        video_stream.set_processed_frame(display_frame)

        # 8. Emit data via WebSocket (cast numpy types to native Python)
        if socketio_instance:
            socketio_instance.emit('fatigue_update', {
                'ear': float(eye_data['ear']),
                'mar': float(yawn_data['mar']),
                'pitch': float(head_data['pitch']),
                'yaw': float(head_data['yaw']),
                'fatigue_index': float(fatigue_data['fatigue_index']),
                'level': str(fatigue_data['level']),
                'level_color': str(fatigue_data['level_color']),
                'components': {k: float(v) for k, v in fatigue_data['components'].items()},
                'is_drowsy': bool(eye_data['is_drowsy']),
                'is_yawning': bool(yawn_data['is_yawning']),
                'is_head_drooping': bool(head_data['is_head_drooping']),
                'blink_count': int(eye_data['blink_count']),
                'yawn_count': int(yawn_data['yawn_count']),
                'blink_rate': float(round(blink_rate, 1)),
                'alert_level': str(alert_data['current_level']),
                'alert_triggered': bool(alert_data['alert_triggered']),
                'total_alerts': int(alert_data['total_alerts']),
                'fps': float(round(video_stream.fps, 1)),
                'timestamp': float(round(time.time() - fatigue_scorer.start_time, 1)),
            })
    else:
        # No face detected
        display_frame = frame.copy()
        display_frame = face_detector.draw_landmarks(display_frame, face_data)
        video_stream.set_processed_frame(display_frame)

        if socketio_instance:
            socketio_instance.emit('fatigue_update', {
                'face_detected': False,
                'fps': float(round(video_stream.fps, 1)),
            })


def _draw_status_overlay(frame, eye_data, yawn_data, head_data, fatigue_data):
    """Draw real-time status indicators on the video frame."""
    h, w = frame.shape[:2]

    # Semi-transparent background for status bar
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (280, 140), (0, 0, 0), -1)
    frame = cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)

    # Status text
    color_map = {
        'alert': (118, 230, 0),     # Green
        'mild': (0, 214, 255),       # Yellow
        'moderate': (0, 145, 255),   # Orange
        'severe': (68, 23, 255),     # Red
    }
    status_color = color_map.get(fatigue_data['level'], (255, 255, 255))

    y = 25
    cv2.putText(frame, f"EAR: {eye_data['ear']:.3f}", (10, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    y += 25
    cv2.putText(frame, f"MAR: {yawn_data['mar']:.3f}", (10, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    y += 25
    cv2.putText(frame, f"Head: P={head_data['pitch']:.0f} Y={head_data['yaw']:.0f}", (10, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1)
    y += 25
    cv2.putText(frame, f"Fatigue: {fatigue_data['fatigue_index']:.0f}/100", (10, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, status_color, 2)
    y += 25
    cv2.putText(frame, f"Level: {fatigue_data['level'].upper()}", (10, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, status_color, 2)

    # Alert indicators
    if eye_data['is_drowsy']:
        cv2.putText(frame, "!! DROWSY !!", (w - 200, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
    if yawn_data['is_yawning']:
        cv2.putText(frame, "YAWNING", (w - 200, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 165, 255), 2)
    if head_data['is_head_drooping']:
        cv2.putText(frame, "HEAD DROOP", (w - 200, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 100, 255), 2)

    return frame


# ─── HTTP Routes ─────────────────────────────────────────────

@dashboard_bp.route('/')
def index():
    """Main dashboard page."""
    return render_template('dashboard.html')


@dashboard_bp.route('/video_feed')
def video_feed():
    """MJPEG video stream endpoint."""
    if video_stream is None or not video_stream.running:
        return "Camera not started", 503
    return Response(
        video_stream.generate_mjpeg(),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )


@dashboard_bp.route('/api/start', methods=['POST'])
def start_monitoring():
    """Start fatigue monitoring."""
    global monitoring_active, video_stream, face_detector

    if monitoring_active:
        return jsonify({'status': 'already_running'})

    try:
        # Wait for the pre-loaded face detector (up to 5s)
        if face_detector is None:
            import time as _time
            for _ in range(50):  # 50 × 100ms = 5s max
                _time.sleep(0.1)
                if face_detector is not None:
                    break
            # Final fallback: load synchronously if pre-load failed
            if face_detector is None:
                face_detector = FaceDetector()

        video_stream = VideoStream()
        video_stream.start()
        monitoring_active = True

        # Reset trackers
        ear_tracker.reset()
        mar_tracker.reset()
        head_pose_estimator.reset()
        fatigue_scorer.reset()

        # Start processing in background
        socketio_instance.start_background_task(_process_frames)

        return jsonify({'status': 'started'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@dashboard_bp.route('/api/stop', methods=['POST'])
def stop_monitoring():
    """Stop fatigue monitoring."""
    global monitoring_active, video_stream

    monitoring_active = False
    if video_stream:
        video_stream.stop()
    alert_manager.dismiss()

    return jsonify({'status': 'stopped'})


@dashboard_bp.route('/api/dismiss', methods=['POST'])
def dismiss_alert():
    """Dismiss current alert."""
    alert_manager.dismiss()
    return jsonify({'status': 'dismissed'})


@dashboard_bp.route('/api/stats')
def get_stats():
    """Get session statistics."""
    return jsonify({
        'session': fatigue_scorer.get_session_stats(),
        'history': fatigue_scorer.get_recent_history(120),
        'alerts': alert_manager.get_alert_log(),
        'sms_status': alert_manager.sms.get_status(),
    })


@dashboard_bp.route('/api/rest_stops')
def get_rest_stops():
    """Find nearby rest stops."""
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)

    if lat is None or lon is None:
        return jsonify({'error': 'lat and lon parameters required'}), 400

    stops = rest_stop_finder.find_nearby(lat, lon)
    return jsonify({'stops': stops})
