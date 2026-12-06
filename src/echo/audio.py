"""Audio conversion, loading and clip cutting.

Interface
- convert(src, dst): any input format to 16 kHz mono WAV through ffmpeg. Never
  modifies src and never overwrites dst.
- load(path): the clip as a NumPy array at 16 kHz mono. Raises if the file is
  not 16 kHz mono, so every system receives identical input.
- split_at_pauses(audio): (start, end) sample boundaries of clips between
  MIN_CLIP_S and MAX_CLIP_S seconds, cut in the longest pauses available.
"""

import subprocess
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf

SAMPLE_RATE = 16000
MIN_CLIP_S = 5.0
MAX_CLIP_S = 20.0
SILENCE_TOP_DB = 35
LEAD_IN_S = 0.3


def convert(src, dst):
    src, dst = Path(src), Path(dst)
    if dst.exists():
        raise FileExistsError(f"{dst} already exists; refusing to overwrite")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(src),
         "-ac", "1", "-ar", str(SAMPLE_RATE), "-c:a", "pcm_s16le", str(dst)],
        check=True,
    )


def load(path):
    audio, rate = sf.read(path, dtype="float32")
    if rate != SAMPLE_RATE or audio.ndim != 1:
        raise ValueError(f"{path} is not 16 kHz mono (rate {rate}, shape {audio.shape})")
    return audio


def split_at_pauses(audio, rate=SAMPLE_RATE):
    """Cut a recording into clips of MIN_CLIP_S to MAX_CLIP_S seconds.

    Pauses are the gaps between non-silent stretches. Each clip ends in the
    longest pause that keeps it within the length limits and leaves at least
    MIN_CLIP_S for the rest. Where no pause fits, the cut goes at the quietest
    point in the allowed window.
    """
    lo, hi = int(MIN_CLIP_S * rate), int(MAX_CLIP_S * rate)
    if len(audio) == 0 or np.max(np.abs(audio)) < 1e-4:
        return []
    speech = librosa.effects.split(audio, top_db=SILENCE_TOP_DB,
                                   frame_length=1024, hop_length=256)
    if len(speech) == 0:
        return []
    start = max(0, int(speech[0][0]) - int(LEAD_IN_S * rate))
    end = min(len(audio), int(speech[-1][1]) + int(LEAD_IN_S * rate))
    if end - start < lo:
        return []
    pauses = [((a_end + b_start) // 2, b_start - a_end)
              for (_, a_end), (b_start, _) in zip(speech[:-1], speech[1:])]

    clips = []
    while end - start > hi:
        allowed = [(gap, cut) for cut, gap in pauses
                   if lo <= cut - start <= hi and end - cut >= lo]
        if allowed:
            cut = max(allowed)[1]
        else:
            cut = _quietest(audio, start + lo, min(start + hi, end - lo), rate)
        clips.append((start, cut))
        start = cut
    clips.append((start, end))
    return clips


def _quietest(audio, first, last, rate):
    hop = rate // 100
    window = audio[first:last]
    rms = librosa.feature.rms(y=window, frame_length=hop * 4, hop_length=hop)[0]
    return first + int(np.argmin(rms)) * hop


def split_into_lines(audio, n, rate=SAMPLE_RATE, top_db=SILENCE_TOP_DB):
    """Cut a read script into its n lines at the n - 1 longest pauses.

    Speech is audio within top_db of the loudest frame. Returns (bounds,
    shortest_cut_pause_s, longest_kept_pause_s). Raises if the recording has
    fewer than n stretches of speech.
    """
    speech = librosa.effects.split(audio, top_db=top_db,
                                   frame_length=1024, hop_length=256)
    if len(speech) < n:
        raise ValueError(f"found {len(speech)} stretches of speech, fewer than {n} lines")
    gaps = [(int(b_start - a_end), i) for i, ((_, a_end), (b_start, _))
            in enumerate(zip(speech[:-1], speech[1:]))]
    ranked = sorted(gaps, reverse=True)
    cut_after = sorted(i for _, i in ranked[:n - 1])
    used = ranked[n - 2][0] / rate if n > 1 else None
    unused = ranked[n - 1][0] / rate if len(ranked) >= n else 0.0
    pad = int(LEAD_IN_S * rate)
    firsts = [0] + [i + 1 for i in cut_after]
    lasts = cut_after + [len(speech) - 1]
    bounds = [(max(0, int(speech[a][0]) - pad), min(len(audio), int(speech[b][1]) + pad))
              for a, b in zip(firsts, lasts)]
    return bounds, used, unused
