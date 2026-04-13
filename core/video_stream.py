"""
Vigilant — Video Stream Manager
Handles webcam capture, frame processing, and MJPEG streaming.
"""

import cv2
import threading
import time
import platform
import config


class VideoStream:
    """Thread-safe video stream from webcam with configurable resolution."""

    def __init__(self, camera_index=None):
        self.camera_index = camera_index if camera_index is not None else config.CAMERA_INDEX
        self.cap = None
        self.frame = None
        self.processed_frame = None
        self.running = False
        self.lock = threading.Lock()
        self.fps = 0
        self._frame_count = 0
        self._fps_start_time = time.time()

    def start(self):
        """Initialize camera and start capture thread."""
        # Use DirectShow backend on Windows for ~3-5x faster camera init
        if platform.system() == 'Windows':
            self.cap = cv2.VideoCapture(self.camera_index, cv2.CAP_DSHOW)
        else:
            self.cap = cv2.VideoCapture(self.camera_index)

        # Minimize internal buffer to avoid stale frames on startup
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
        self.cap.set(cv2.CAP_PROP_FPS, config.TARGET_FPS)

        if not self.cap.isOpened():
            raise RuntimeError(f"Cannot open camera at index {self.camera_index}")

        # Warm-up read: grab the first frame so the stream is instantly ready
        ret, frame = self.cap.read()
        if ret:
            self.frame = frame

        self.running = True
        self._frame_updated = True  # Signal that a frame is already available
        self._processed_frame_updated = False
        thread = threading.Thread(target=self._capture_loop, daemon=True)
        thread.start()
        return self

    def _capture_loop(self):
        """Continuously capture frames from the camera."""
        while self.running:
            ret, frame = self.cap.read()
            if not ret:
                continue

            with self.lock:
                self.frame = frame
                self._frame_updated = True

            # Calculate FPS
            self._frame_count += 1
            elapsed = time.time() - self._fps_start_time
            if elapsed >= 1.0:
                self.fps = self._frame_count / elapsed
                self._frame_count = 0
                self._fps_start_time = time.time()

            # Removed time.sleep() here — cap.read() itself blocks at the exact camera framerate
            # adding a sleep here halves the framerate or causes buffer lag!
            
        # Release the camera inside the thread that created it
        if self.cap is not None:
            self.cap.release()

    def read(self):
        """Get the latest frame (thread-safe). Returns None if no new frame."""
        with self.lock:
            if self.frame is None or not self._frame_updated:
                return None
            self._frame_updated = False
            return self.frame.copy()

    def set_processed_frame(self, frame):
        """Store the processed frame with overlays for streaming."""
        with self.lock:
            self.processed_frame = frame
            self._processed_frame_updated = True

    def get_processed_frame(self):
        """Get the latest processed frame for web streaming (non-consuming)."""
        with self.lock:
            if self.processed_frame is None:
                return None
            return self.processed_frame.copy()

    def generate_mjpeg(self):
        """Generator that yields MJPEG frames for Flask streaming."""
        while self.running:
            # Always show the latest processed frame
            frame = self.get_processed_frame()
            if frame is None:
                # No frame processed yet — show raw camera frame as fallback
                with self.lock:
                    if self.frame is not None:
                        frame = self.frame.copy()
            if frame is None:
                time.sleep(0.03)
                continue

            ret, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
            if not ret:
                continue

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')

            time.sleep(1.0 / config.TARGET_FPS)

    def stop(self):
        """Signal the capture thread to stop and release resources."""
        self.running = False
        
    def __del__(self):
        self.stop()
