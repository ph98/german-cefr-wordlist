#!/usr/bin/env python3
"""
Create Phase 1 input: map frequency ranks to CEFR prior levels.
Input: phase0_lemmas.tsv
Output: phase1_input.tsv with (freq_rank, lemma, prior_level)
"""

INPUT_FILE = "data/phase0_lemmas.tsv"
OUTPUT_FILE = "data/phase1_input.tsv"

# Frequency-to-CEFR mapping (from PRD §6)
CUTOFFS = [
    (1, 700, "A1"),
    (701, 1500, "A2"),
    (1501, 3000, "B1"),
    (3001, 6000, "B2"),
    (6001, 10000, "C1"),
    (10001, 100000, "C2"),
]

def get_prior_level(rank):
    """Map freq_rank to prior CEFR level."""
    for low, high, level in CUTOFFS:
        if low <= rank <= high:
            return level
    return "C2"  # fallback for anything above

print(f"Reading {INPUT_FILE}...")
with open(INPUT_FILE) as f:
    rows = [line.rstrip().split("\t") for line in f]

print(f"Read {len(rows)} lemmas")

# Write with priors
print(f"Writing {OUTPUT_FILE}...")
with open(OUTPUT_FILE, "w") as out:
    for row in rows:
        rank = int(row[0])
        lemma = row[1]
        prior = get_prior_level(rank)
        out.write(f"{rank}\t{lemma}\t{prior}\n")

print(f"✓ Phase 1 input ready: {OUTPUT_FILE}")
print("\nSample (first 20):")
with open(OUTPUT_FILE) as f:
    for i, line in enumerate(f):
        if i >= 20:
            break
        print(f"  {line.rstrip()}")
