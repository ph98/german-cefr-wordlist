# German CEFR Word List — Project Plan & PRD

A reproducible pipeline that turns the **Leipzig `deu_news` frequency list** (CC BY 4.0) into a **CEFR‑leveled German lemma list** (`lemma → A1…C2`), cleanly licensed for **commercial** use and ready to publish on GitHub.

---

## 1. Goal & legal rationale

**Goal.** Produce `german_cefr_wordlist.{csv,json}` — one row per German lemma with a CEFR level (A1, A2, B1, B2, C1, C2). Nothing else is required in the output; you will join your own dictionary for translations, gender, plurals, examples, etc.

**Why this is clean for commercial use.**
- The **word selection and frequency order** come from the Leipzig Corpora Collection, licensed **CC BY 4.0** — commercial use allowed, attribution required, no share‑alike.
- **Word frequency is a fact**, not a copyrightable creative selection.
- The **CEFR level annotations are your own derived work** (produced by your algorithm + model), not copied from Goethe‑Institut, Profile Deutsch, or any exam body.
- Result: you may publish and sell, provided you **attribute Leipzig** and add a **disclaimer** that levels are independent approximations not affiliated with any exam provider. *(This is practical guidance, not legal advice.)*

---

## 2. Scope

**In scope**
- Cleaning + lemmatization of the frequency list (using your dictionary as the filter).
- CEFR level assignment per lemma.
- Multi‑phase verification.
- Licensing + GitHub publication.

**Out of scope** (you handle via your dictionary)
- Translations, article/gender, plural forms, example sentences, audio, POS disambiguation for display.

---

## 3. Output schema

Core (the minimum you asked for): `lemma`, `level`. Carry the extra two columns through the pipeline — they cost nothing and help QA + your dictionary join. Drop them at the end if you want.

```json
{ "lemma": "Haus", "level": "A1", "pos": "NOUN", "freq_rank": 87 }
```

| Field       | Source            | Notes                                              |
|-------------|-------------------|----------------------------------------------------|
| `lemma`     | Phase 0           | Canonical headword from your dictionary            |
| `level`     | Phase 1           | One of `A1 A2 B1 B2 C1 C2`                          |
| `pos`       | Phase 0 (optional)| From your dictionary if available                  |
| `freq_rank` | Phase 0           | 1 = most frequent (after cleaning & aggregation)   |

---

## 4. Pipeline overview

```
Phase 0  Data prep        deterministic (Python; your dictionary as filter)   → clean ranked lemma list
Phase 1  Level assignment cheap LLM, batched, frequency‑anchored              → lemma + level
Phase 2  Verification     scripts + independent LLM pass + adjudication        → validated list
Phase 3  License & publish docs + LICENSE + attribution + GitHub release       → public dataset
```

**Model choice per task**

| Task                                   | Tool / model                         | Why                                                        |
|----------------------------------------|--------------------------------------|------------------------------------------------------------|
| Phase 0 cleaning / lemmatization       | **No LLM** — Python + your dictionary | Deterministic, free, higher quality than an LLM            |
| Phase 0 fallback (no‑code path)        | Claude **Haiku 4.5**                 | Cheap; only if you can't run Python                        |
| Phase 1 bulk level assignment          | Claude **Haiku 4.5** (`claude-haiku-4-5-20251001`) | Cheap/fast; good enough when anchored to frequency band |
| Phase 2 independent second pass        | Claude **Sonnet 4.6** (`claude-sonnet-4-6`) | Stronger, independent judgment for cross‑check      |
| Phase 2 adjudication of disagreements  | Claude **Sonnet 4.6** (or Opus for hard cases) | Resolves the small set of conflicts                 |

> Message/usage limits vary by plan and change over time — check `support.claude.com`. The **API route with Haiku removes the daily‑limit problem entirely** (a script loops through all batches). If you're on the consumer app, use the resumable batching in §9.

---

## 5. Phase 0 — Data prep (deterministic)

**Input.** From Leipzig (`https://wortschatz.uni-leipzig.de/en/download/German`), download e.g. `deu_news_2022_1M.tar.gz`. Inside, use the `*-words.txt` file. Typical layout is tab‑separated **`id  word  frequency`** (no header) — **confirm your file's exact columns before running.**

**Steps**
1. Parse the words file → `(surface_form, frequency)`.
2. **Filter against your dictionary** (the key move): look each surface form up in your dictionary to resolve its canonical headword. Keep only forms that resolve; drop the rest. This single step removes most junk, fragments, proper nouns, and foreign words, and gives you clean lemmas for free.
3. **Aggregate** frequencies onto the headword (sum the forms that map to the same lemma).
4. **Rank** headwords by aggregated frequency (1 = most frequent).
5. **Truncate** to the top **N = 12,000–16,000** lemmas (beyond ~16k you're past C2 utility).
6. Attach `pos` from your dictionary if you have it.
7. Write `phase0_lemmas.tsv`: `freq_rank<TAB>lemma<TAB>pos`.

**Reference implementation** (adapt column indices to your files):

```python
# phase0_prep.py  — no LLM, no network needed once files are local
import csv, json
from collections import defaultdict

LEIPZIG_WORDS = "deu_news_2022_1M-words.txt"   # cols: id \t word \t frequency
DICT_PATH     = "my_dictionary.json"           # { surface_or_lemma: {"lemma": "...", "pos": "..."} }
TOP_N         = 14000

# 1) load your dictionary (surface form -> canonical headword)
with open(DICT_PATH, encoding="utf-8") as f:
    DICT = json.load(f)

def resolve(form):
    """Return (lemma, pos) if the form is in your dictionary, else None."""
    hit = DICT.get(form) or DICT.get(form.lower()) or DICT.get(form.capitalize())
    if not hit:
        return None
    return hit["lemma"], hit.get("pos", "")

# 2) parse Leipzig + filter against dictionary + aggregate
freq = defaultdict(int)
pos_of = {}
with open(LEIPZIG_WORDS, encoding="utf-8") as f:
    for row in csv.reader(f, delimiter="\t"):
        if len(row) < 3:
            continue
        word, count = row[1], int(row[2])
        r = resolve(word)
        if not r:
            continue                      # drops junk / proper nouns / foreign / inflected noise
        lemma, pos = r
        freq[lemma] += count
        pos_of.setdefault(lemma, pos)

# 3) rank + truncate
ranked = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:TOP_N]

# 4) write
with open("phase0_lemmas.tsv", "w", encoding="utf-8") as out:
    for rank, (lemma, _) in enumerate(ranked, start=1):
        out.write(f"{rank}\t{lemma}\t{pos_of.get(lemma,'')}\n")

print(f"Wrote {len(ranked)} lemmas to phase0_lemmas.tsv")
```

> **No dictionary join available?** Use spaCy instead: `pip install spacy && python -m spacy download de_core_news_lg`, lemmatize each form, drop `PROPN`/`NUM`/`SYM`/`X` and tokens with digits or length 1, dedupe by lemma keeping the highest frequency. **Do not** filter on capitalization — German capitalizes all nouns.

**Phase 0 done when:** `phase0_lemmas.tsv` has ~12–16k clean, deduplicated lemmas in frequency order, visually free of junk in the first/last 100 lines.

---

## 6. Frequency → CEFR prior (config)

Map each lemma's `freq_rank` to a **prior level** that anchors the model. Tune these cutoffs against your anchor set (§8, QA6).

| `freq_rank` range | prior level |
|-------------------|-------------|
| 1 – 700           | A1          |
| 701 – 1,500       | A2          |
| 1,501 – 3,000     | B1          |
| 3,001 – 6,000     | B2          |
| 6,001 – 10,000    | C1          |
| 10,001+           | C2          |

The model is allowed to move **at most one band** from the prior. This constraint is what keeps a cheap model consistent and prevents it from wandering.

Produce `phase1_input.tsv` by appending the prior: `freq_rank<TAB>lemma<TAB>prior` (one quick script using the table above).

---

## 7. Phase 1 — Level assignment (LLM, batched)

**Model:** Claude Haiku 4.5. **Temperature:** 0–0.2. **Batch size:** 100 lemmas per request.

### Master prompt (copy verbatim)

```
You are an expert in German as a foreign language (DaF) and in CEFR vocabulary
leveling. You assign each German lemma a single CEFR level: A1, A2, B1, B2, C1, or C2.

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

You will receive a batch. Each line is:
  freq_rank <TAB> lemma <TAB> prior
where `prior` is a frequency-based suggested level.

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
- No header, no numbering, no commentary, no markdown, no blank lines.

Here is the batch:
<<<PASTE 100 LINES OF freq_rank \t lemma \t prior HERE>>>
```

### Output
Append each batch's output to `phase1_levels.tsv` (`lemma<TAB>level`). After all batches, drop rows with level `X` and re‑attach `pos`/`freq_rank` from Phase 0 by lemma.

---

## 8. Phase 2 — Verification plan (multi‑phase QA)

Run these in order. Gate publication on the acceptance criteria at the end.

**QA1 — Integrity (script).** Every Phase‑1 input lemma has exactly one output line; `level ∈ {A1,A2,B1,B2,C1,C2,X}`; no duplicate lemmas; input/output counts match.

**QA2 — Frequency sanity (script).** Convert levels to ordinals (A1=1 … C2=6). Flag: any lemma whose final band differs from its prior by **more than one** (shouldn't happen if Rule 2 held); any **A1** with `freq_rank > 3000`; any **C1/C2** with `freq_rank < 1000`. Review flagged rows.

**QA3 — Morphological family consistency (script + optional LLM).** Group lemmas sharing a stem (e.g. `arbeit‑`: *Arbeit, arbeiten, Arbeiter, arbeitslos*). Flag families spanning **more than two** levels and review — related words usually cluster within 1–2 bands.

**QA4 — Independent second pass (Sonnet 4.6, blind).** Re‑level the **same** lemmas with the master prompt using Sonnet 4.6, **without** showing it the Phase‑1 labels. Compute agreement vs Phase 1:
- exact‑match %
- within‑1‑band %

Send every lemma where the two passes differ by **≥1 band** to QA5.

**QA5 — Adjudication (Sonnet 4.6 / Opus or human).** For each disagreement, present both proposed levels + `freq_rank` and require the model to output a final level **with a one‑line rationale**. Human‑review any it's unsure about.

**QA6 — Anchor (gold) set.** Hand‑curate **100–200 lemmas** with expert‑confident levels (seed from your own knowledge / dictionary). Measure pipeline accuracy against it every run.

**QA7 — Distribution check (script).** Print the level histogram. Expect a roughly pyramid‑ish shape (A1 a compact core, growth through B1/B2, taper at C1/C2). Investigate any empty or runaway band.

### Acceptance criteria (release gate)
- QA1 passes 100%.
- QA4: **within‑1‑band ≥ 90%** (exact match will be moderate — CEFR leveling is inherently fuzzy even among experts, so within‑1‑band is the meaningful metric).
- QA6: **within‑1‑band ≥ 90%** against the anchor set.
- All QA2/QA3 flagged rows reviewed and resolved.

---

## 9. Execution schedule (daily‑limit‑friendly)

For ~14,000 lemmas at 100/batch = **140 batches** per LLM pass.

| Step                         | LLM calls            | How to chunk                                                       |
|------------------------------|----------------------|--------------------------------------------------------------------|
| Phase 0 prep                 | none                 | One sitting, offline.                                              |
| Phase 1 assignment           | 140 batches          | Do K batches per session; track progress (below).                 |
| Phase 2 QA1–QA3, QA7         | none                 | Scripts, one sitting.                                              |
| Phase 2 QA4 second pass      | 140 batches          | Same batching as Phase 1.                                          |
| Phase 2 QA5 adjudication     | only the conflicts   | Usually a few hundred lines; one or two sessions.                 |
| Phase 3 publish              | none                 | One sitting.                                                       |

**Resumable batching convention (consumer app):**
- Name outputs `levels_00001-00100.tsv`, `levels_00101-00200.tsv`, …
- Keep a `progress.txt` with the index of the next un‑run batch.
- A tiny merge script concatenates them in order into `phase1_levels.tsv`.
- This lets you stop/resume across days without losing place or double‑processing.

**API alternative (recommended if available):** a single Python loop over batches using the Anthropic SDK with `claude-haiku-4-5-20251001`, temperature 0.1, sleeping between calls — no daily ceiling, finishes both passes unattended. Confirm current SDK syntax at `docs.claude.com`.

---

## 10. Phase 3 — License & publish

**Licenses**
- **Dataset** (`*.csv`, `*.json`): **CC BY 4.0** — compatible with the Leipzig source, allows commercial use, requires attribution.
- **Code** (scripts, prompts): **MIT** (or Apache‑2.0).

**Required repo files**

| File                | Purpose                                                                                  |
|---------------------|------------------------------------------------------------------------------------------|
| `README.md`         | What it is, schema, how levels were derived, license, attribution, disclaimer            |
| `LICENSE`           | CC BY 4.0 text (data)                                                                     |
| `LICENSE-CODE`      | MIT text (scripts)                                                                        |
| `NOTICE.md`         | Leipzig attribution + citations (below)                                                   |
| `METHODOLOGY.md`    | Pipeline, frequency cutoffs, QA results — establishes credibility and non‑Goethe origin  |
| `DATA_DICTIONARY.md`| Field definitions                                                                         |
| `CHANGELOG.md`      | Versioned changes                                                                         |
| `data/`             | `german_cefr_wordlist.csv` + `.json`                                                      |
| `scripts/`          | `phase0_prep.py`, merge/QA scripts                                                        |
| `prompts/`          | The master prompt(s)                                                                      |
| `anchors/`          | The gold set used for QA6                                                                 |

**Attribution to put in `NOTICE.md`**
```
This dataset is derived from the Leipzig Corpora Collection (deu_news),
licensed under CC BY 4.0.

Dataset: Leipzig Corpora Collection (2022): German news corpus.
  https://corpora.uni-leipzig.de?corpusId=deu_news_2022
Method: D. Goldhahn, T. Eckart & U. Quasthoff (2012): Building Large Monolingual
  Dictionaries at the Leipzig Corpora Collection: From 100 to 200 Languages.
  Proceedings of LREC 2012.

CEFR level annotations © <YOUR NAME>, released under CC BY 4.0.
```

**Disclaimer for `README.md`**
```
CEFR levels in this dataset are produced by an automated, frequency-anchored,
model-assisted process and are approximations. This project is independent and
is NOT affiliated with, endorsed by, or derived from the Goethe-Institut,
Profile Deutsch, telc, ÖSD, or any examination body. Provided "as is".
```

**Publish steps**
1. `git init`, add files, ensure both license files present.
2. Commit; push to a new public GitHub repo.
3. Tag a release (`v1.0.0`). Optionally mint a **Zenodo DOI** for citability.

---

## 11. Definition of done
- `data/german_cefr_wordlist.{csv,json}` present, ~12–16k lemmas, every row has a valid level.
- All §8 acceptance criteria met and recorded in `METHODOLOGY.md`.
- License, attribution, and disclaimer files in place.
- Public GitHub release tagged.

## 12. Known limitations (state these honestly in the repo)
- Frequency‑anchored leveling approximates a curriculum; it will not match any specific exam syllabus.
- News‑corpus frequency skews toward formal/current‑affairs vocabulary; everyday‑spoken items may rank lower than in a learner's intuition.
- Exact‑match agreement between independent CEFR raters is inherently moderate; within‑1‑band is the realistic quality bar.