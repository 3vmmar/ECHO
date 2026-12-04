"""Comparison of systems on held-out speakers: tables, bootstrap and success criteria.

Interface
- clip_scores(clips, predictions): one row per clip with speaker_id, clip_id,
  mixed_language and strict and relaxed Scores.
- tables(results): results maps a system name to its clip_scores rows.
  Returns pooled and per-speaker WER (strict and relaxed) and CER per system,
  with mixed-language and Arabic-only clips also reported separately.
- bootstrap(results, base, other, resamples=2000, seed=42, relaxed=False): the
  paired pooled WER difference base minus other (positive means other is
  better) and its 95% percentile interval. Each resample draws whole speakers
  with all their clips and pairs the systems within it.
- success(results, base="A", adapted="C", min_improved_fraction=5/6): the three proposal
  criteria for adapted versus base.
- current_hashes(): scorer version and hashes of the protocol, split, scoring
  lists and scorer source, as frozen in configs/frozen.json.
- frozen_mismatches(): fields where the current files differ from frozen.json.
"""

import json
import math

import numpy as np

from echo import paths, records
from echo.scoring import SCORER_VERSION, Score, score


def clip_scores(clips, predictions):
    return [{"speaker_id": c["speaker_id"], "clip_id": c["clip_id"],
             "mixed_language": c["mixed_language"],
             "strict": score(c["reference"], predictions[c["clip_id"]]),
             "relaxed": score(c["reference"], predictions[c["clip_id"]], relaxed=True)}
            for c in clips]


def _summary(rows):
    strict = sum((r["strict"] for r in rows), Score())
    relaxed = sum((r["relaxed"] for r in rows), Score())
    return {"clips": len(rows), "words": strict.words, "wer": strict.wer,
            "wer_relaxed": relaxed.wer, "cer": strict.cer}


def _speakers(rows):
    out = {}
    for r in rows:
        out.setdefault(r["speaker_id"], []).append(r)
    return dict(sorted(out.items()))


def tables(results):
    return {
        "pooled": {s: _summary(rows) for s, rows in results.items()},
        "speakers": {s: {k: _summary(v) for k, v in _speakers(rows).items()}
                     for s, rows in results.items()},
        "mixed_language": {s: {"mixed": _summary([r for r in rows if r["mixed_language"]]),
                               "arabic_only": _summary([r for r in rows if not r["mixed_language"]])}
                           for s, rows in results.items()},
    }


def _speaker_counts(rows, kind):
    """(speakers, errors per speaker, words per speaker)."""
    by = _speakers(rows)
    errs, words = [], []
    for spk_rows in by.values():
        s = sum((r[kind] for r in spk_rows), Score())
        errs.append(s.word_sub + s.word_del + s.word_ins)
        words.append(s.words)
    return list(by), np.array(errs, dtype=float), np.array(words, dtype=float)


def bootstrap(results, base, other, resamples=2000, seed=42, relaxed=False):
    kind = "relaxed" if relaxed else "strict"
    spk_a, err_a, words_a = _speaker_counts(results[base], kind)
    spk_b, err_b, words_b = _speaker_counts(results[other], kind)
    if spk_a != spk_b or not np.array_equal(words_a, words_b):
        raise ValueError("systems must be scored on the same clips and references")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(spk_a), size=(resamples, len(spk_a)))
    w = words_a[idx].sum(axis=1)
    diffs = err_a[idx].sum(axis=1) / w - err_b[idx].sum(axis=1) / w
    wer_a, wer_b = err_a.sum() / words_a.sum(), err_b.sum() / words_a.sum()
    return {"base": base, "other": other, "scoring": kind, "resamples": resamples, "seed": seed,
            "speakers": len(spk_a), "wer_base": wer_a, "wer_other": wer_b,
            "difference": wer_a - wer_b, "relative_reduction": (wer_a - wer_b) / wer_a,
            "ci_low": float(np.percentile(diffs, 2.5)), "ci_high": float(np.percentile(diffs, 97.5))}


def success(results, base="A", adapted="C", min_improved_fraction=5 / 6):
    """The proposal asked for improvement on 5 of 6 test speakers; with test
    programmes as the unit the same share is required: ceil(5/6 of them)."""
    t = tables({base: results[base], adapted: results[adapted]})
    min_improved = math.ceil(min_improved_fraction * len(t["speakers"][base]) - 1e-9)
    pa, pc = t["pooled"][base], t["pooled"][adapted]
    rel = (pa["wer"] - pc["wer"]) / pa["wer"]
    improved = [s for s in t["speakers"][base]
                if t["speakers"][adapted][s]["wer"] < t["speakers"][base][s]["wer"]]
    criteria = {
        "relative_reduction": {"value": rel, "target": 0.10, "met": rel >= 0.10},
        "speakers_improved": {"value": len(improved), "of": len(t["speakers"][base]),
                              "target": min_improved, "met": len(improved) >= min_improved,
                              "speakers": improved},
        "relaxed_reduction": {"value": pa["wer_relaxed"] - pc["wer_relaxed"], "target": "> 0",
                              "met": pa["wer_relaxed"] - pc["wer_relaxed"] > 0},
    }
    return {"base": base, "adapted": adapted, "criteria": criteria,
            "all_met": all(c["met"] for c in criteria.values())}


def current_hashes():
    return {
        "scorer_version": SCORER_VERSION,
        "protocol_sha256": records.file_hash(paths.CONFIG_DIR / "protocol.json"),
        "split_sha256": records.file_hash(paths.CONFIG_DIR / "split.json"),
        "split_public_sha256": records.file_hash(paths.CONFIG_DIR / "split_public.json"),
        "hesitations_sha256": records.file_hash(paths.SCORING_CONFIG_DIR / "hesitations.txt"),
        "alt_spellings_sha256": records.file_hash(paths.SCORING_CONFIG_DIR / "alt_spellings.tsv"),
        "scorer_source_sha256": records.dir_hash(paths.REPO_ROOT / "src" / "echo" / "scoring"),
    }


def frozen_mismatches():
    frozen = json.loads((paths.CONFIG_DIR / "frozen.json").read_text(encoding="utf-8"))
    return [k for k, v in current_hashes().items() if frozen.get(k) != v]
