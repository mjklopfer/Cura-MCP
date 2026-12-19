"""Synthetic data only: these tests never open a microphone or network endpoint."""
from array import array
import importlib.util
import io
import math
from pathlib import Path
import sys
import unittest
import wave

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/cura-print-monitor/scripts/check_audio_sample.py'
SPEC = importlib.util.spec_from_file_location('audio_sample_check', SCRIPT)
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)


def wav(values, rate=48000):
    samples = array('h', values)
    if sys.byteorder != 'little':
        samples.byteswap()
    out = io.BytesIO()
    with wave.open(out, 'wb') as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(rate)
        stream.writeframes(samples.tobytes())
    return out.getvalue()


class AudioReadinessTests(unittest.TestCase):
    def test_signal_is_not_claimed_to_be_printer_motion(self):
        data = wav(int(4000*math.sin(i*.1)) for i in range(48000))
        result = checker.assess(data)
        self.assertTrue(result['usable_for_audio_assessment'])
        self.assertFalse(result['motion_source_verified'])
        self.assertEqual(result['duration_seconds'], 1)

    def test_silence_constant_and_tiny_signal_are_excluded(self):
        for values in ([0]*48000, [5000]*48000, [1,-1]*24000):
            result = checker.assess(wav(values))
            self.assertFalse(result['usable_for_audio_assessment'])
            self.assertEqual(result['state'], 'signal_unverified')

    def test_empty_malformed_and_truncated_samples_are_rejected(self):
        for data in (b'', b'not audio', wav([1000,-1000]*24000)[:-100]):
            self.assertFalse(checker.assess(data)['usable_for_audio_assessment'])

    def test_unexpected_rate_short_burst_and_size_are_rejected(self):
        for data in (wav([1000,-1000]*24000,16000), wav([1000]*10), b'x'*(checker.MAX_BYTES+1)):
            self.assertEqual(checker.assess(data)['state'], 'invalid_audio')

    def test_clipping_is_not_a_healthy_signal(self):
        self.assertEqual(checker.assess(wav([32767,-32768]*24000))['state'], 'signal_degraded')

    def test_invalid_threshold_cannot_silently_enable_audio(self):
        for threshold in (float('nan'), float('inf'), -121, 1):
            with self.assertRaises(ValueError):
                checker.assess(b'', threshold)


if __name__ == '__main__':
    unittest.main()
