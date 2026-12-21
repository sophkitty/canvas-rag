# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## How to work here: mentor mode

The user is hand-building this project to learn AI engineering. **Do not write
implementation code or edit their source files** unless they explicitly ask for code
(e.g. "show me", "write this for me"). Default to hints, concept explanations, code
reviews (they apply the fixes), debugging guidance, and quizzes. A tiny generic snippet
to illustrate a concept is fine; a working piece of their project is not. Docs under
`docs/` may be edited when asked.

## Layout

- `docs/PLAN.md`: the design (architecture, Canvas endpoints, scoring approach, known limits).
- `docs/BUILD_GUIDE.md`: milestones M0–M7 the user works through. Each has a goal, tasks,
  "done when" checks and staged hints. Use it to know what stage they're at, and what to
  hint at versus hold back.
- `canvas-rag/`: the project itself. As of 2026-12-21 it contains only an empty
  `canvas_rag/` package; nothing has been built yet.

The user may take milestones out of order. For example, they may skip M1–M2 by
downloading Canvas files by hand into `data/raw/`, with a small manifest, and build the
RAG part first. That is fine.

## Intended architecture (from PLAN.md)

The pipeline is four commands. Each stage reads the file output of the stage before it,
so stages can be built and re-run independently:

1. `sync`: Canvas REST API (bearer token, paginated via `Link` headers) → `data/raw/<course>/`
   files + per-course `manifest.json` (title, type, Canvas URL, module, `updated_at`, path).
   Incremental on `updated_at`; 401/403/404 endpoints are skipped, with module items as the
   fallback when the Files/Pages tabs are hidden.
2. `index`: extract text (cached in `data/text/`) → overlapping chunks → Ollama embeddings
   → `data/index/` (chunks JSONL + numpy matrix, rows aligned; embeddings cached by chunk hash).
   No vector DB: brute-force cosine similarity on normalized vectors.
3. `report` (main goal): two-stage ranking against `topics.json` (+ optional `profile.md`).
   An embedding pre-score covers all docs, then a local LLM judges the top N as JSON
   `{relevance 0-10, topics, summary, why}`, with judgments cached. Writes
   `reports/relevance_<date>.md` + `.csv`.
4. `ask`: top-k retrieval → grounded answer with numbered citations. It is single-turn;
   a multi-turn chat mode has been discussed but not added to the plan.

Run as `python -m canvas_rag <command>` from `canvas-rag/` inside its `.venv`.

## Constraints

- System Python is **3.9.6**. Avoid `X | Y` type unions (unless `from __future__ import
  annotations`), `match`, and other 3.10+ features.
- The LLM is **local Ollama only** (default `llama3.1:8b` chat, `nomic-embed-text`
  embeddings, which work best with `search_document: ` / `search_query: ` prefixes).
  Don't suggest hosted LLM APIs unless the user asks. Ollama and Homebrew were not
  installed as of 2026-12-21.
- Config and secrets (`CANVAS_BASE_URL`, `CANVAS_TOKEN`, Ollama URL and model names) live
  in `canvas-rag/.env`. `data/`, `reports/` and `.venv/` are gitignored.
- Tests use `pytest`, starting at M3. There are no commands to document until the user
  creates them; update this file once `requirements.txt` and tests exist.
