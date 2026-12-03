"""Word and character edit alignment for echo.scoring (internal to the package).

Returns substitution, deletion and insertion counts so WER and CER can be
pooled across clips and speakers.
"""


def edit_counts(ref, hyp):
    """(substitutions, deletions, insertions) turning sequence ref into hyp.

    Among alignments with the minimum total edits, the one with the fewest
    substitutions is chosen, so the counts are deterministic.
    """
    # Each cell holds (total edits, substitutions, deletions, insertions).
    prev = [(j, 0, 0, j) for j in range(len(hyp) + 1)]
    for i in range(1, len(ref) + 1):
        cur = [(i, 0, i, 0)]
        for j in range(1, len(hyp) + 1):
            if ref[i - 1] == hyp[j - 1]:
                cur.append(prev[j - 1])
                continue
            s, d, n = prev[j - 1], prev[j], cur[j - 1]
            cur.append(min(
                (s[0] + 1, s[1] + 1, s[2], s[3]),
                (d[0] + 1, d[1], d[2] + 1, d[3]),
                (n[0] + 1, n[1], n[2], n[3] + 1),
            ))
        prev = cur
    _, sub, dele, ins = prev[-1]
    return sub, dele, ins
