"""Descriptive notebook diagnostics, separate from the frozen scoring rules."""

import json
import re
from collections import Counter

from echo import corpus, paths
from echo.scoring import normalize


def english_counts(clips, predictions):
    """Return reference and missed token counts, matching occurrences within each clip."""
    total = missed = 0
    for clip in clips:
        ref = Counter(w for w in normalize(clip["reference"]).split() if re.search("[a-z]", w))
        hyp = Counter(normalize(predictions[clip["clip_id"]]).split())
        total += ref.total()
        missed += (ref - hyp).total()
    return total, missed


def excessive_length(clips, predictions):
    """Count outputs longer than twice the raw reference word count."""
    return sum(len(predictions[c["clip_id"]].split()) > 2 * len(c["reference"].split()) for c in clips)


def test_inputs(report):
    """Load only archived test predictions. Public report tables need no private inputs."""
    files = {s: paths.PREDICTIONS_DIR / info["file"] for s, info in report["predictions"].items()}
    if not all(f.is_file() for f in files.values()):
        print("Skipping clip diagnostics. Restore the archived test predictions to enable them.")
        return [], {}
    clips = corpus.diary_clips("test")
    if not clips or any(not c["reference"] for c in clips):
        print("Skipping clip diagnostics. Restore the test manifest and reference transcripts to enable them.")
        return [], {}
    ids = {c["clip_id"] for c in clips}
    predictions = {}
    addendum = report.get("frozen_addendum", {})
    for system, file in files.items():
        data = json.loads(file.read_text(encoding="utf-8"))
        meta, saved = data["meta"], report["predictions"][system]
        expected = addendum["b2"]["system"] if system == "B2" else system
        added = system in {"A-T", "B2"} or system in addendum.get("selected", {})
        if (len(clips) != report["tables"]["pooled"][system]["clips"]
                or len(ids) != len(clips) or ids != set(data["predictions"])
                or meta["partition"] != "test" or meta["system"] != expected
                or meta["protocol_hash"] != report["frozen"]["protocol_sha256"]
                or (added and meta.get("addendum_hash") != addendum["addendum_sha256"])
                or meta["revision"] != saved["revision"]
                or (meta.get("adapter") or {}).get("sha256") != (saved.get("adapter") or {}).get("sha256")):
            raise ValueError(f"{file.name} or the current test clips differ from the archived evaluation.")
        predictions[system] = data["predictions"]
    return clips, predictions


def cost_figure(cost):
    """Align accuracy and training memory by run so even coincident points have distinct labels."""
    import matplotlib.pyplot as plt

    rows = cost.sort_values(["val_wer_%", "run"]).reset_index(drop=True)
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(11, 0.36 * len(rows) + 1.8), layout="constrained")
    for ax, column, label in zip(axes, ("val_wer_%", "train_peak_gb"),
                                 ("Full validation strict WER (%)", "Peak training GPU memory (GB)")):
        for method, group in rows.groupby("method"):
            color, marker = ("#176599", "o") if method == "LoRA" else ("#903c74", "s")
            ax.scatter(group[column], group.index, color=color, marker=marker, label=method, zorder=3)
        ax.set_xlabel(label)
        ax.grid(alpha=0.25)
        ax.margins(x=0.08)
    axes[0].set_yticks(rows.index, [f"R{r['round']}  {r['run']}" for _, r in rows.iterrows()])
    axes[0].invert_yaxis()
    axes[1].legend(loc="lower right", bbox_to_anchor=(1, 1), ncol=2, frameon=False)
    return fig
