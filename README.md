# German CEFR Word List

A reproducible pipeline that turns the Hermit Dave FrequencyWords list into a CEFR-leveled German lemma list.

## Overview

This project provides a clean, commercially-usable list of German lemmas with their corresponding CEFR levels. The levels are assigned using a frequency-anchored approach assisted by Large Language Models (Gemini/Claude).

## Project Structure

- data/: Contains the raw frequency list, intermediate lemmas, and the final CEFR-leveled outputs.
- scripts/: Python and Node.js scripts for each phase of the pipeline.
- PRD.md: The original Product Requirements Document and methodology.

## Getting Started

1. Install dependencies:
   pip install spacy
   python -m spacy download de_core_news_lg
   npm install

2. Configure environment:
   - Copy .env.example to .env
   - Add your GEMINI_API_KEY or ANTHROPIC_API_KEY.

3. Run the pipeline:
   - Phase 0: python scripts/phase0_prep.py
   - Map Priors: python scripts/phase1_map_prior.py
   - Phase 1: node scripts/phase1_gemini.js

## Licensing

- Dataset: Based on [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (MIT License, Copyright (c) 2016 Hermit Dave)
- Code: MIT
