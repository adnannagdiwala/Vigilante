"""
Vigilant — Unit Tests for EAR Calculator
"""

import unittest
import numpy as np
from core.ear_calculator import compute_ear, EARTracker


class TestComputeEAR(unittest.TestCase):
    """Test the EAR computation formula."""

    def test_open_eye(self):
        """Open eye should have EAR > 0.2"""
        # Simulated open eye landmarks (wide apart vertically)
        eye = [
            (0, 50),     # p1: left corner
            (25, 30),    # p2: upper left
            (50, 28),    # p3: upper right
            (75, 50),    # p4: right corner
            (50, 70),    # p5: lower right
            (25, 72),    # p6: lower left
        ]
        ear = compute_ear(eye)
        self.assertGreater(ear, 0.2)

    def test_closed_eye(self):
        """Closed eye should have EAR < 0.15"""
        # Simulated closed eye (flat vertically)
        eye = [
            (0, 50),     # p1: left corner
            (25, 49),    # p2: upper left
            (50, 48),    # p3: upper right
            (75, 50),    # p4: right corner
            (50, 51),    # p5: lower right
            (25, 52),    # p6: lower left
        ]
        ear = compute_ear(eye)
        self.assertLess(ear, 0.15)

    def test_symmetry(self):
        """Symmetric eye should produce consistent EAR."""
        eye = [
            (0, 50), (20, 35), (40, 35),
            (60, 50), (40, 65), (20, 65),
        ]
        ear = compute_ear(eye)
        self.assertAlmostEqual(ear, compute_ear(eye), places=5)

    def test_zero_horizontal(self):
        """Same left and right corner should return 0."""
        eye = [
            (50, 50), (25, 30), (50, 28),
            (50, 50), (50, 70), (25, 72),
        ]
        ear = compute_ear(eye)
        self.assertEqual(ear, 0.0)


class TestEARTracker(unittest.TestCase):
    """Test the EAR tracker state machine."""

    def test_initial_state(self):
        """Tracker should start with no drowsiness."""
        tracker = EARTracker()
        self.assertFalse(tracker.is_drowsy)
        self.assertEqual(tracker.blink_count, 0)

    def test_drowsy_after_sustained_low_ear(self):
        """Should detect drowsiness after consecutive low-EAR frames."""
        tracker = EARTracker()
        # Simulate closed eyes
        closed_eye = [
            (0, 50), (25, 49), (50, 48),
            (75, 50), (50, 51), (25, 52),
        ]
        # Run for many frames
        for _ in range(20):
            result = tracker.update(closed_eye, closed_eye)

        self.assertTrue(result['is_drowsy'])

    def test_blink_detection(self):
        """Short eye closure should count as a blink, not drowsiness."""
        tracker = EARTracker()
        open_eye = [
            (0, 50), (25, 30), (50, 28),
            (75, 50), (50, 70), (25, 72),
        ]
        closed_eye = [
            (0, 50), (25, 49), (50, 48),
            (75, 50), (50, 51), (25, 52),
        ]

        # Open eyes for a while
        for _ in range(10):
            tracker.update(open_eye, open_eye)

        # Brief close (3-5 frames = blink)
        for _ in range(4):
            tracker.update(closed_eye, closed_eye)

        # Open again  
        result = tracker.update(open_eye, open_eye)

        self.assertFalse(result['is_drowsy'])
        self.assertEqual(result['blink_count'], 1)

    def test_reset(self):
        """Reset should clear all state."""
        tracker = EARTracker()
        tracker.blink_count = 5
        tracker.is_drowsy = True
        tracker.reset()
        self.assertFalse(tracker.is_drowsy)
        self.assertEqual(tracker.blink_count, 0)


if __name__ == '__main__':
    unittest.main()
