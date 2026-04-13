"""
Vigilant — Unit Tests for Fatigue Scorer
"""

import unittest
from core.fatigue_scorer import FatigueScorer


class TestFatigueScorer(unittest.TestCase):
    """Test the multi-factor fatigue scoring system."""

    def _make_data(self, eye=0, yawn=0, head=0):
        """Create test input data dicts."""
        eye_data = {'eye_closure_score': eye}
        yawn_data = {'yawn_score': yawn}
        head_data = {'head_score': head}
        return eye_data, yawn_data, head_data

    def test_initial_score_is_zero(self):
        """Initial score should be 0."""
        scorer = FatigueScorer()
        self.assertEqual(scorer.smoothed_score, 0.0)

    def test_all_zero_inputs(self):
        """All zero inputs should produce zero fatigue."""
        scorer = FatigueScorer()
        eye_data, yawn_data, head_data = self._make_data(0, 0, 0)
        result = scorer.update(eye_data, yawn_data, head_data)
        self.assertEqual(result['fatigue_index'], 0.0)
        self.assertEqual(result['level'], 'alert')

    def test_severe_fatigue(self):
        """High inputs should produce severe fatigue after sustained updates."""
        scorer = FatigueScorer()
        eye_data, yawn_data, head_data = self._make_data(100, 100, 100)

        # Run multiple updates to let EMA converge
        for _ in range(50):
            result = scorer.update(eye_data, yawn_data, head_data)

        self.assertGreater(result['fatigue_index'], 75)
        self.assertEqual(result['level'], 'severe')

    def test_eye_dominant(self):
        """Eye closure alone should contribute significantly."""
        scorer = FatigueScorer()
        eye_data, yawn_data, head_data = self._make_data(80, 0, 0)

        for _ in range(30):
            result = scorer.update(eye_data, yawn_data, head_data)

        # Weight is 0.45 * 80 = 36 → mild level
        self.assertGreater(result['fatigue_index'], 30)

    def test_ema_smoothing(self):
        """Score should change gradually due to EMA."""
        scorer = FatigueScorer()

        # Start with zero
        eye_data, yawn_data, head_data = self._make_data(0, 0, 0)
        result1 = scorer.update(eye_data, yawn_data, head_data)

        # Jump to high
        eye_data, yawn_data, head_data = self._make_data(100, 100, 100)
        result2 = scorer.update(eye_data, yawn_data, head_data)

        # Should NOT immediately be 100 due to smoothing
        self.assertLess(result2['fatigue_index'], 50)

    def test_level_colors(self):
        """Correct colors should be returned for each level."""
        scorer = FatigueScorer()
        assert scorer._get_level.__call__

        scorer.smoothed_score = 10
        level, color = scorer._get_level()
        self.assertEqual(level, 'alert')
        self.assertEqual(color, '#00e676')

        scorer.smoothed_score = 40
        level, color = scorer._get_level()
        self.assertEqual(level, 'mild')

        scorer.smoothed_score = 60
        level, color = scorer._get_level()
        self.assertEqual(level, 'moderate')

        scorer.smoothed_score = 90
        level, color = scorer._get_level()
        self.assertEqual(level, 'severe')

    def test_session_stats(self):
        """Session stats should calculate correctly."""
        scorer = FatigueScorer()
        eye_data, yawn_data, head_data = self._make_data(50, 50, 50)

        for _ in range(10):
            scorer.update(eye_data, yawn_data, head_data)

        stats = scorer.get_session_stats()
        self.assertIn('avg_score', stats)
        self.assertIn('max_score', stats)
        self.assertIn('duration', stats)
        self.assertGreater(stats['max_score'], 0)

    def test_reset(self):
        """Reset should clear all state."""
        scorer = FatigueScorer()
        eye_data, yawn_data, head_data = self._make_data(100, 100, 100)

        for _ in range(10):
            scorer.update(eye_data, yawn_data, head_data)

        scorer.reset()
        self.assertEqual(scorer.smoothed_score, 0.0)
        self.assertEqual(len(scorer.history), 0)


if __name__ == '__main__':
    unittest.main()
