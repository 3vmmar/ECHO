"""Tests for echo.audio through its interface, on synthetic audio."""

import numpy as np

from echo.audio import MAX_CLIP_S, MIN_CLIP_S, SAMPLE_RATE, split_at_pauses


def bursts(lengths_s, gap_s=0.6):
    """Tone bursts of the given lengths separated by silent gaps."""
    t = np.arange(int(SAMPLE_RATE * max(lengths_s))) / SAMPLE_RATE
    tone = 0.3 * np.sin(2 * np.pi * 220 * t).astype(np.float32)
    gap = np.zeros(int(SAMPLE_RATE * gap_s), dtype=np.float32)
    parts = [gap]
    for length in lengths_s:
        parts += [tone[: int(SAMPLE_RATE * length)], gap]
    return np.concatenate(parts)


def check(clips):
    for a, b in clips:
        assert MIN_CLIP_S <= (b - a) / SAMPLE_RATE <= MAX_CLIP_S
    for (_, b), (a, _) in zip(clips[:-1], clips[1:]):
        assert b == a


def test_clips_respect_length_limits_and_are_contiguous():
    clips = split_at_pauses(bursts([3, 4, 2, 6, 3, 5, 4, 2, 7, 3]))
    assert len(clips) > 1
    check(clips)


def test_cuts_fall_in_pauses():
    audio = bursts([4, 4, 4, 4, 4, 4])
    for _, b in split_at_pauses(audio)[:-1]:
        assert np.all(audio[b - 80:b + 80] == 0)


def test_long_speech_without_pauses_is_still_cut():
    check(split_at_pauses(bursts([45])))


def test_too_short_or_silent_gives_no_clips():
    assert split_at_pauses(bursts([2])) == []
    assert split_at_pauses(np.zeros(SAMPLE_RATE * 30, dtype=np.float32)) == []
