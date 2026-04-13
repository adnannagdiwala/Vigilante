"""
Vigilant — Audio Alert System
Plays escalating audio alerts using pygame mixer.
Runs audio in a separate thread to avoid blocking the main detection loop.
"""

import os
import threading
import time

import config

# Try to initialize pygame mixer; gracefully degrade if unavailable
_mixer_available = False
try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    _mixer_available = True
except Exception:
    pass


def _generate_beep_sound():
    """Generate a simple beep WAV file programmatically if sound files don't exist."""
    import wave
    import struct
    import math

    os.makedirs(config.SOUND_DIR, exist_ok=True)

    for filename, freq, duration, volume in [
        ("beep.wav", 800, 0.3, 0.5),
        ("alarm.wav", 1200, 1.0, 0.8),
        ("severe_alarm.wav", 1600, 2.0, 1.0),
    ]:
        filepath = os.path.join(config.SOUND_DIR, filename)
        if os.path.exists(filepath):
            continue

        sample_rate = 44100
        num_samples = int(sample_rate * duration)

        with wave.open(filepath, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)

            for i in range(num_samples):
                t = i / sample_rate
                # Add harmonics for a richer alarm sound
                value = volume * 32767 * (
                    0.6 * math.sin(2 * math.pi * freq * t) +
                    0.3 * math.sin(2 * math.pi * freq * 2 * t) +
                    0.1 * math.sin(2 * math.pi * freq * 3 * t)
                )
                # Apply envelope (fade in/out)
                envelope = 1.0
                fade_samples = int(sample_rate * 0.02)
                if i < fade_samples:
                    envelope = i / fade_samples
                elif i > num_samples - fade_samples:
                    envelope = (num_samples - i) / fade_samples
                value *= envelope
                wav_file.writeframes(struct.pack('<h', int(value)))


# Generate sound files on import
try:
    _generate_beep_sound()
except Exception:
    pass


class AudioAlert:
    """
    Manages audio alert playback with threading support.

    - Level 1 (Mild): Short beep
    - Level 2 (Moderate): Loud alarm
    - Level 3 (Severe): Continuous severe alarm
    """

    def __init__(self):
        self.is_playing = False
        self._stop_event = threading.Event()
        self._current_thread = None

    def play_beep(self):
        """Play a short beep sound (Level 1)."""
        self._play_sound(config.SOUND_BEEP, loop=False)

    def play_alarm(self):
        """Play alarm sound on loop (Level 2)."""
        self._play_sound(config.SOUND_ALARM, loop=True)

    def play_severe_alarm(self):
        """Play severe alarm on loop (Level 3)."""
        self._play_sound(config.SOUND_SEVERE, loop=True)

    def _play_sound(self, filepath, loop=False):
        """Play a sound file in a separate thread."""
        if not _mixer_available:
            return
        if not os.path.exists(filepath):
            return

        self.stop()

        self._stop_event.clear()
        self.is_playing = True
        self._current_thread = threading.Thread(
            target=self._play_thread,
            args=(filepath, loop),
            daemon=True
        )
        self._current_thread.start()

    def _play_thread(self, filepath, loop):
        """Thread target for playing audio."""
        try:
            sound = pygame.mixer.Sound(filepath)
            if loop:
                sound.play(loops=-1)
            else:
                sound.play()

            # Wait until stopped or sound ends
            while not self._stop_event.is_set():
                if not loop and not pygame.mixer.get_busy():
                    break
                time.sleep(0.1)

            sound.stop()
        except Exception:
            pass
        finally:
            self.is_playing = False

    def stop(self):
        """Stop any currently playing sound."""
        self._stop_event.set()
        if _mixer_available:
            try:
                pygame.mixer.stop()
            except Exception:
                pass
        self.is_playing = False

    def cleanup(self):
        """Clean up audio resources."""
        self.stop()
        if _mixer_available:
            try:
                pygame.mixer.quit()
            except Exception:
                pass
