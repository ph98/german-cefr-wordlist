#!/usr/bin/env python3
"""
Phase 0: Data prep — lemmatize, deduplicate, rank German words by frequency.
Input: de_full.txt (word frequency format)
Output: phase0_lemmas.tsv (freq_rank, lemma, pos)
"""

import spacy
from collections import defaultdict
import sys

# Configuration
INPUT_FILE = "data/de_full.txt"
OUTPUT_FILE = "data/phase0_lemmas.tsv"
TOP_N = 14000

# Load German spaCy model
print("Loading spaCy German model...")
try:
    nlp = spacy.load("de_core_news_lg")
except OSError:
    print("Model not found. Installing...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "spacy", "download", "de_core_news_lg"])
    nlp = spacy.load("de_core_news_lg")

# Parse input file and aggregate by lemma
print(f"Processing {INPUT_FILE}...")
freq = defaultdict(int)
pos_of = {}

with open(INPUT_FILE, encoding="utf-8") as f:
    for line_num, line in enumerate(f, 1):
        parts = line.strip().split()
        if len(parts) < 2:
            continue
        word = parts[0]
        try:
            count = int(parts[1])
        except ValueError:
            continue

        # Lemmatize with spaCy
        doc = nlp(word)
        if not doc or len(doc) == 0:
            continue

        token = doc[0]
        pos = token.pos_
        lemma = token.lemma_

        # Filter: skip proper nouns, numbers, symbols, punctuation, X (unknown)
        if pos in {"PROPN", "NUM", "SYM", "PUNCT", "X"}:
            continue

        # Skip tokens with digits or single-char tokens (except single-letter words)
        if any(c.isdigit() for c in word) or (len(word) == 1 and pos not in {"NOUN"}):
            continue

        # Aggregate
        freq[lemma] += count
        pos_of.setdefault(lemma, pos)

        if (line_num % 5000) == 0:
            print(f"  Processed {line_num} lines, {len(freq)} unique lemmas...")

print(f"\nTotal unique lemmas before ranking: {len(freq)}")

# Rank by frequency
ranked = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:TOP_N]
print(f"Kept top {len(ranked)} lemmas (out of {TOP_N} target)")

# Write output
print(f"Writing {OUTPUT_FILE}...")
with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
    for rank, (lemma, _) in enumerate(ranked, start=1):
        pos = pos_of.get(lemma, "")
        out.write(f"{rank}\t{lemma}\t{pos}\n")

print(f"\n✓ Phase 0 complete: {len(ranked)} lemmas in {OUTPUT_FILE}")
