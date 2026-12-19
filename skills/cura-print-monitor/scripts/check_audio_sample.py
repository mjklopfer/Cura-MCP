"""Check an already-authorized MCP WAV sample. No microphone/network access."""
import argparse
from array import array
import io
import json
import math
from pathlib import Path
import sys
import wave

MAX_BYTES = 4 * 1024 * 1024


def assess(data, min_rms_dbfs=-65.0):
    if not math.isfinite(min_rms_dbfs) or not -120 <= min_rms_dbfs <= 0:
        raise ValueError('min_rms_dbfs must be finite and between -120 and 0')
    result = {'usable_for_audio_assessment': False, 'motion_source_verified': False}
    if not data:
        return dict(result, state='no_data', reason='No WAV data received')
    if len(data) > MAX_BYTES:
        return dict(result, state='invalid_audio', reason='Sample exceeds size limit')
    try:
        with wave.open(io.BytesIO(data), 'rb') as stream:
            rate, channels, width = stream.getframerate(), stream.getnchannels(), stream.getsampwidth()
            frames = stream.getnframes()
            # Match the existing MCP microphone capture contract, not arbitrary audio.
            if (rate, channels, width, stream.getcomptype()) != (48000, 1, 2, 'NONE'):
                return dict(result, state='invalid_audio', reason='Expected 48000 Hz mono PCM16 WAV')
            if frames < rate or frames > 30 * rate:
                return dict(result, state='invalid_audio', reason='Expected a complete 1-30 second burst')
            pcm = stream.readframes(frames)
            if len(pcm) != frames * channels * width:
                return dict(result, state='invalid_audio', reason='Truncated PCM data')
    except (wave.Error, EOFError, ValueError):
        return dict(result, state='invalid_audio', reason='Unreadable WAV header/data')
    samples = array('h', pcm)
    if sys.byteorder != 'little':
        samples.byteswap()
    mean = math.fsum(samples) / len(samples)
    # A stuck nonzero sample is not an active acoustic signal; remove DC first.
    rms = math.sqrt(math.fsum((s-mean)**2 for s in samples) / len(samples)) / 32768
    dbfs = 20 * math.log10(rms) if rms else None
    clipping = sum(abs(s) >= 32760 for s in samples) / len(samples)
    result.update(duration_seconds=frames/rate, sample_rate=rate, channels=channels,
                  ac_rms_dbfs=dbfs, peak_fraction=max(abs(s) for s in samples)/32768,
                  dc_offset_fraction=mean/32768, clipping_fraction=clipping,
                  min_rms_dbfs=min_rms_dbfs)
    if dbfs is None or dbfs < min_rms_dbfs:
        return dict(result, state='signal_unverified', reason='Silent, stuck or very quiet sample; exclude audio until a controlled normal-motion recheck verifies signal')
    if clipping > .01:
        return dict(result, state='signal_degraded', reason='Substantial clipping; exclude audio until gain/source is checked and a fresh sample passes')
    return dict(result, usable_for_audio_assessment=True, state='signal_present',
                reason='Nontrivial signal present; this does not identify printer motion or distinguish speech/ambient noise')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wav_file', type=Path)
    parser.add_argument('--min-rms-dbfs', type=float, default=-65.0)
    args = parser.parse_args()
    try:
        with args.wav_file.open('rb') as source:
            data = source.read(MAX_BYTES+1)
        result = assess(data, args.min_rms_dbfs)
    except (OSError, ValueError) as exc:
        result = {'usable_for_audio_assessment': False, 'state': 'check_failed',
                  'reason': 'Cannot read sample or invalid check configuration',
                  'error_type': type(exc).__name__}
    print(json.dumps(result, allow_nan=False))
    return 0 if result['usable_for_audio_assessment'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
