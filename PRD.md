# German CEFR Word List — Project Plan & PRD

A reproducible pipeline that turns the **Hermit Dave FrequencyWords list** (MIT) into a **CEFR‑leveled German lemma list** (`lemma → A1…C2`), cleanly licensed for **commercial** use and ready to publish on GitHub.

---

## 1. Goal & legal rationale

**Goal.** Produce `german_cefr_wordlist.{csv,json}` — one row per German lemma with a CEFR level (A1, A2, B1, B2, C1, C2).

**Why this is clean for commercial use.**
- The **word selection and frequency order** come from the Hermit Dave FrequencyWords project, licensed **MIT**.
- The **CEFR level annotations are your own derived work** (produced by your algorithm + model).
- Result: you may publish and sell, provided you **attribute Hermit Dave** and add the MIT license notice.

---

## 2. Scope

**In scope**
- Cleaning + lemmatization of the frequency list (using spaCy). [COMPLETED]
- CEFR level assignment per lemma (Gemini API).
- Multi‑phase verification (Gemini API).
- Licensing + GitHub publication.

---

## 3. Output schema

```json
{ "lemma": "Haus", "level": "A1", "pos": "NOUN", "freq_rank": 87 }
```

| Field       | Source            | Notes                                              |
|-------------|-------------------|----------------------------------------------------|
| `lemma`     | Phase 0           | Canonical headword from spaCy lemmatization        |
| `level`     | Phase 1           | One of `A1 A2 B1 B2 C1 C2`                          |
| `pos`       | Phase 0           | From spaCy if available                            |
| `freq_rank` | Phase 0           | 1 = most frequent                                  |

---

## 4. Pipeline overview

```
Phase 0  Data prep        deterministic (Python + spaCy)                      → [DONE] data/phase0_lemmas.tsv
Phase 1  Level assignment Gemini API, batched, frequency‑anchored             → data/phase1_levels_gemini.tsv
Phase 2  Verification     scripts + independent Gemini pass + adjudication     → validated list
Phase 3  License & publish docs + LICENSE + attribution + GitHub release       → public dataset
```

**Model choice per task**

| Task                                   | Tool / model                         | Why                                                        |
|----------------------------------------|--------------------------------------|------------------------------------------------------------|
| Phase 0 cleaning / lemmatization       | **Python + spaCy** (`de_core_news_lg`) | Deterministic, high quality lemmatization.                 |
| Phase 1 bulk level assignment          | **Gemini 1.5 Flash**                 | Fast, large context window for batching, cost-effective.   |
| Phase 2 independent second pass        | **Gemini 1.5 Pro**                   | Stronger reasoning for cross‑check.                        |
| Phase 2 adjudication of disagreements  | **Gemini 1.5 Pro**                   | Resolves the small set of conflicts.                       |

---

## 5. Phase 0 — Data prep (COMPLETED)

**Input.** Hermit Dave `de_full.txt` (surface forms + frequencies).

**Implementation.** `scripts/phase0_prep.py`
1. Lemmatizes surface forms using spaCy `de_core_news_lg`.
2. Aggregates frequencies onto the canonical lemma.
3. Ranks lemmas by total frequency.
4. Truncates to top 14,000.
5. Output: `data/phase0_lemmas.tsv`.

---

## 6. Frequency → CEFR prior (config)

Map each lemma's `freq_rank` to a **prior level** to anchor the model.

| `freq_rank` range | prior level |
|-------------------|-------------|
| 1 – 700           | A1          |
| 701 – 1,500       | A2          |
| 1,501 – 3,000     | B1          |
| 3,001 – 6,000     | B2          |
| 6,001 – 10,000    | C1          |
| 10,001+           | C2          |

Implementation: `scripts/phase1_map_prior.py` → `data/phase1_input.tsv`.

---

## 7. Phase 1 — Level assignment (Gemini API)

**Model:** Gemini 1.5 Flash. **Batch size:** 500 lemmas per request.
**Implementation:** `scripts/phase1_gemini.js`

### Master prompt

```
You are an expert in German as a foreign language (DaF) and in CEFR vocabulary leveling. You assign each German lemma a single CEFR level: A1, A2, B1, B2, C1, or C2.

CEFR vocabulary guide:
- A1: basic survival words — concrete everyday objects, core function words...
... [Full CEFR guide in prompt] ...

Rules:
1. Use 'prior' as your anchor.
2. You may move AT MOST ONE band from the prior.
3. Judge the most common everyday sense.
4. Output 'X' for non-learning words (proper nouns, junk).

Output format: lemma <TAB> level
```

---

## 8. Phase 2 — Verification plan

**QA1 — Integrity.** Script verification of line counts and level validity.
**QA2 — Normalization.** Clean up any formatting inconsistencies (e.g., extra line numbers). Implementation: `scripts/normalize_gemini_output.py`.
**QA3 — Independent pass.** Use Gemini 1.5 Pro to verify a subset or the full list without seeing Phase 1 labels.
**QA4 — Adjudication.** Resolve differences between Flash and Pro passes.

---

## 9. Phase 3 — License & publish

- **Dataset**: MIT
- **Code**: MIT
- **Required Files**: `README.md`, `LICENSE`, `data/`, `scripts/`.

---

## 10. Definition of done
- `data/german_cefr_wordlist.csv` present.
- High agreement between independent LLM passes.
- Working tree clean and pushed to GitHub.
