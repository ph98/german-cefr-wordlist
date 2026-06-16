#!/usr/bin/env python3
"""
Phase 1: Assign CEFR levels using Claude Haiku.
Batches 100 lemmas per request, saves outputs incrementally.
Requires: anthropic package and ANTHROPIC_API_KEY env var.
"""

import os
import sys
from pathlib import Path

try:
    from anthropic import Anthropic
except ImportError:
    print("Installing anthropic package...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "anthropic"])
    from anthropic import Anthropic

INPUT_FILE = "data/phase1_input.tsv"
OUTPUT_DIR = "phase1_outputs"
BATCH_SIZE = 100
OUTPUT_FILE = "data/phase1_levels.tsv"

# Create output directory
Path(OUTPUT_DIR).mkdir(exist_ok=True)

# Master prompt from PRD §7
SYSTEM_PROMPT = """You are an expert in German as a foreign language (DaF) and in CEFR vocabulary leveling. You assign each German lemma a single CEFR level: A1, A2, B1, B2, C1, or C2.

CEFR vocabulary guide:
- A1: basic survival words — concrete everyday objects, core function words
  (articles, pronouns, common prepositions/conjunctions), numbers, greetings,
  family, food, immediate needs.
- A2: everyday routines, simple shopping/travel/directions, frequent verbs and
  common adjectives, basic time expressions.
- B1: opinions, experiences, plans, work/study topics, common connectors, and
  abstract concepts that are nonetheless frequent in daily life.
- B2: more abstract and argumentative vocabulary, nuance, register awareness,
  standard but lower-frequency words, common specialized everyday domains.
- C1: sophisticated, abstract, idiomatic, formal/academic vocabulary; precise,
  lower-frequency words.
- C2: rare, highly specialized, literary, archaic, or very precise/nuanced terms.

Rules:
1. Use `prior` as your anchor. Keep it unless the word's concreteness/abstractness,
   register, or typical teaching placement clearly justifies a change.
2. You may move AT MOST ONE band from the prior (e.g. prior B1 → only A2/B1/B2).
3. Judge the most common everyday sense of the word.
4. If a line is clearly NOT a normal German learning word (proper noun, foreign
   word, fragment, abbreviation), output level `X` so it can be removed.

Output format — STRICT:
- One line per input line, in the SAME ORDER.
- Each line exactly: lemma <TAB> level
- No header, no numbering, no commentary, no markdown, no blank lines."""

def read_input():
    """Read phase1_input.tsv, return list of (rank, lemma, prior)."""
    rows = []
    with open(INPUT_FILE) as f:
        for line in f:
            parts = line.rstrip().split("\t")
            if len(parts) >= 3:
                rows.append((int(parts[0]), parts[1], parts[2]))
    return rows

def batch_rows(rows, batch_size):
    """Yield batches of rows."""
    for i in range(0, len(rows), batch_size):
        yield rows[i:i+batch_size]

def format_batch(rows):
    """Format a batch for the LLM prompt."""
    lines = []
    for rank, lemma, prior in rows:
        lines.append(f"{rank}\t{lemma}\t{prior}")
    return "\n".join(lines)

def process_batch(client, batch_num, rows):
    """Send batch to Claude Haiku, return (lemma, level) pairs."""
    batch_text = format_batch(rows)
    user_message = f"Here is the batch:\n{batch_text}"

    print(f"  [Batch {batch_num}] Sending {len(rows)} lemmas to Claude Haiku...")

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=4096,
        temperature=0.1,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}]
    )

    output_lines = response.content[0].text.strip().split("\n")
    results = []
    for line in output_lines:
        if line.strip():
            parts = line.split("\t")
            if len(parts) >= 2:
                lemma = parts[0].strip()
                level = parts[1].strip()
                results.append((lemma, level))

    if len(results) != len(rows):
        print(f"    WARNING: Expected {len(rows)} outputs, got {len(results)}")

    return results

def main():
    # Check API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY not set")
        print("Set it with: export ANTHROPIC_API_KEY='your-key-here'")
        sys.exit(1)

    client = Anthropic()
    rows = read_input()
    print(f"Loaded {len(rows)} lemmas from {INPUT_FILE}")

    total_batches = (len(rows) + BATCH_SIZE - 1) // BATCH_SIZE
    print(f"Will process {total_batches} batches of {BATCH_SIZE}")

    all_results = []

    # Process batches
    for batch_num, batch_rows in enumerate(batch_rows(rows, BATCH_SIZE), start=1):
        try:
            results = process_batch(client, batch_num, batch_rows)
            all_results.extend(results)

            # Save intermediate result
            batch_file = f"{OUTPUT_DIR}/levels_{batch_num:05d}.tsv"
            with open(batch_file, "w") as f:
                for lemma, level in results:
                    f.write(f"{lemma}\t{level}\n")

            print(f"    ✓ Batch {batch_num}/{total_batches} saved to {batch_file}")
        except Exception as e:
            print(f"    ✗ Batch {batch_num} failed: {e}")
            sys.exit(1)

    # Merge all results into phase1_levels.tsv
    print(f"\nMerging {total_batches} batches into {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, "w") as out:
        for lemma, level in all_results:
            out.write(f"{lemma}\t{level}\n")

    print(f"✓ Phase 1 complete: {len(all_results)} lemmas with levels in {OUTPUT_FILE}")
    print(f"\nUsage stats:")
    print(f"  Input lemmas:  {len(rows)}")
    print(f"  Output lemmas: {len(all_results)}")

if __name__ == "__main__":
    main()
