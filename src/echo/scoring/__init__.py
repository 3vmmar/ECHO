"""The single scoring function, applied identically to references and to every system.

Interface
- SCORER_VERSION: changed on any rule change and frozen before test inference.
- normalize(text, relaxed=False): the text the scorer compares.
- score(references, hypotheses, relaxed=False): a Score with word and
  character error counts (substitutions, deletions, insertions, reference
  length), pooled over all pairs. Score.wer and Score.cer follow from them.
  CER is computed without spaces. Scores add up with +, for pooling.

Callers and tests import only from echo.scoring. The modules normalize,
numbers and align are internal to this package.

Strict rules (the primary score)
- Remove diacritics and Tatweel.
- Fold Alef variants to bare Alef and final Alef Maqsura to Ya. Keep Ta
  Marbuta distinct from Ha.
- Remove punctuation and standardize whitespace.
- Canonicalize digit glyphs and recognized cardinal-number expressions to digits.
- Keep English words in Latin script, lowercased.
- Drop the non-lexical hesitations listed in configs/scoring/hesitations.txt.
- No automatic clitic splitting; the transcription guide decides clitic spacing.

Relaxed rules (a sensitivity check only)
- The strict rules plus word-final Ta Marbuta/Ha folding and the alternative
  spellings in configs/scoring/alt_spellings.tsv.
"""

from dataclasses import dataclass

from echo.scoring import normalize as _rules
from echo.scoring.align import edit_counts

SCORER_VERSION = "0.1-dev"


def normalize(text, relaxed=False):
    return _rules.relaxed(text) if relaxed else _rules.strict(text)


@dataclass(frozen=True)
class Score:
    word_sub: int = 0
    word_del: int = 0
    word_ins: int = 0
    words: int = 0
    char_sub: int = 0
    char_del: int = 0
    char_ins: int = 0
    chars: int = 0

    def __add__(self, other):
        return Score(*(a + b for a, b in zip(self.counts(), other.counts())))

    def counts(self):
        return (self.word_sub, self.word_del, self.word_ins, self.words,
                self.char_sub, self.char_del, self.char_ins, self.chars)

    @property
    def wer(self):
        return (self.word_sub + self.word_del + self.word_ins) / self.words if self.words else float("nan")

    @property
    def cer(self):
        return (self.char_sub + self.char_del + self.char_ins) / self.chars if self.chars else float("nan")


def score(references, hypotheses, relaxed=False):
    if isinstance(references, str):
        references, hypotheses = [references], [hypotheses]
    if len(references) != len(hypotheses):
        raise ValueError("references and hypotheses differ in length")
    total = Score()
    for ref, hyp in zip(references, hypotheses):
        r, h = normalize(ref, relaxed).split(), normalize(hyp, relaxed).split()
        rc, hc = "".join(r), "".join(h)
        total += Score(*edit_counts(r, h), len(r), *edit_counts(rc, hc), len(rc))
    return total
