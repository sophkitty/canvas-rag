# Canvas RAG Bot: Plan

A local tool that pulls your Canvas course material, indexes it, and produces a
**relevance report**: which materials matter for AI engineering work, ranked and
tagged by topic. It runs fully on your Mac with a local Ollama model, so no course
content leaves your machine (apart from the Canvas download).

## Decisions so far

| Choice      | Decision                                                  |
|-------------|-----------------------------------------------------------|
| Data source | Canvas REST API with a personal access token              |
| LLM         | Local, via Ollama (chat model + embedding model)          |
| Interface   | Command line                                              |
| Main output | Automatic relevance report (Markdown + CSV)               |
| Extra       | `ask` command for questions about your material (small add-on) |

## Machine notes

- Apple Silicon (arm64), 16 GB RAM: fits an 8B chat model comfortably.
- Python 3.9.6 (system): code will stay 3.9-compatible and run in a `.venv`.
- **Ollama is not installed** and Homebrew isn't either. You install it from
  https://ollama.com/download, then run:
  `ollama pull llama3.1:8b` and `ollama pull nomic-embed-text`.
  Both model names will be settings you can change.

## Architecture

```
Canvas API ──sync──▶ data/raw/<course>/   (files, pages, assignments, syllabus + manifest.json)
                         │
                       index ── extract text ─▶ chunk ─▶ embed (Ollama) ─▶ data/index/
                         │
             ┌───────────┴────────────┐
           report                    ask
  embedding pre-score per topic   retrieve top chunks
  → LLM judges top N docs         → LLM answers with citations
  → reports/relevance_<date>.md / .csv
```

Storage is plain files: `numpy` embeddings plus JSONL metadata. There's no vector
database to install, and at course-material scale (thousands of chunks) a brute-force
search takes milliseconds.

## Project layout

```
canvas-rag/
  PLAN.md
  README.md              setup + usage
  requirements.txt       requests, pypdf, python-docx, python-pptx, beautifulsoup4, numpy, python-dotenv
  .env.example           CANVAS_BASE_URL, CANVAS_TOKEN, OLLAMA_URL, CHAT_MODEL, EMBED_MODEL
  .gitignore             .env, data/, reports/, .venv/
  topics.json            AI engineering focus areas (editable)
  profile.md             optional: describe your own AI work to personalize scoring
  canvas_rag/
    __main__.py          `python -m canvas_rag ...`
    cli.py               argparse commands
    config.py            loads .env, paths
    canvas_sync.py       Canvas API client + downloader
    extract.py           text extraction per file type
    chunk.py             overlapping text chunks
    ollama_client.py     embed + chat over Ollama HTTP API
    index.py             build/load index, similarity search
    report.py            relevance scoring + report writer
    ask.py               question answering with sources
```

## Step 1: Canvas sync (`sync`)

- Check the token via `GET /api/v1/users/self`. A bad token stops with a clear message.
- Courses come from `GET /courses?state[]=available&state[]=completed`, which includes
  past courses. Locked or date-restricted courses are skipped. `--course` filters by
  id or name.
- Per course, gather content from several endpoints, because students often lack
  access to some tabs:
  - Files: `/courses/:id/files`. If that's forbidden, fall back to file items found in modules.
  - Pages: `/courses/:id/pages` plus page items in modules, then fetch each body.
  - Assignments: descriptions (HTML).
  - Syllabus: `include[]=syllabus_body`.
  - Modules: record each item's module name for context in the report.
- Sync only downloads supported types: pdf, docx, pptx, html, md, txt, ipynb, py.
  It skips files over 50 MB (configurable).
- Sync is incremental: a file is skipped when its `updated_at` hasn't changed since the last sync.
- Each course gets a `manifest.json` (title, type, Canvas URL, module, updated_at, local path).
- Endpoints that return 401/403/404 are logged as "no access" and skipped. They don't stop the run.

## Step 2: Index (`index`)

- Text extraction: pypdf (PDF), python-docx, python-pptx (slides + speaker notes),
  BeautifulSoup (HTML), JSON cells (notebooks), plain read (txt/md/py).
- Extracted text is cached in `data/text/`, so re-indexing doesn't re-parse PDFs.
- Chunks are ~220 words with ~40 words of overlap, each prefixed with "Course · Title"
  to improve retrieval.
- Embeddings come from Ollama `/api/embed` in batches, normalized for cosine
  similarity. They're cached by chunk hash, so only new or changed chunks get
  embedded again.
- Near-empty documents (e.g. scanned PDFs with no text layer) are listed as
  "no extractable text" rather than silently dropped.

## Step 3: Relevance report (`report`), the main feature

Scoring runs in two stages to keep it fast on a local model:

1. **Embedding pre-score (all docs).** Each topic in `topics.json` (plus `profile.md`,
   if filled in) is embedded. For each document and topic, the pre-score is the mean
   similarity of the document's best 3 chunks. This ranks every document cheaply.
2. **LLM judgment (top N docs, default 40, `--llm-top`).** The local model gets the
   course, title, type and the best-matching excerpts. It returns JSON:
   `relevance 0–10`, `topics`, a one-sentence `summary`, and `why` it helps (or doesn't).
   The prompt is told to rate admin content (due dates, grading policy) low.
   Judgments are cached, so re-runs only judge new or changed docs.

Default topics (edit `topics.json` freely):
LLMs & prompting · RAG & vector search · embeddings & NLP · deep learning fundamentals ·
fine-tuning & training · agents & tool use · evaluation & testing of ML systems ·
MLOps / deployment / serving · data engineering & pipelines · math & statistics foundations ·
software engineering for AI · AI safety, ethics & governance.

Report output (`reports/relevance_YYYY-MM-DD.md` + `.csv`):
- A summary table per course: number of documents, plus counts of high- and medium-relevance ones.
- **High (7–10):** title linked to Canvas, course, score, topics, summary, why.
- **Medium (4–6):** compact table.
- **Low / not judged:** counts and a short list.
- **By topic:** each topic with its high- and medium-relevance materials.
- `--no-llm` produces a fast, embedding-only ranking.

## Step 4: Ask (`ask`), the add-on

`python -m canvas_rag ask "what did my courses cover on transformers?"` retrieves the
top 6 chunks, has the model answer from them only, and cites `[1] Course · Title (Canvas link)`.
`--course` narrows the search to one course.

## Step 5: Status (`status`)

Checks Canvas connectivity, that Ollama is running, and that both models are pulled.
It also shows counts of courses, documents, chunks and the last sync time.

## Testing

- Offline smoke test with sample PDF, DOCX, PPTX and HTML files, plus a fake embedder
  and fake chat. It covers the extraction, index, report and ask paths without
  needing Canvas or Ollama.
- Then a real run against your Canvas once you've added the token and installed Ollama.

## What you'll need to do

1. Create a Canvas token: Canvas → Account → Settings → **New Access Token**.
   Copy it into `.env` along with your school's Canvas URL (e.g. `https://yourschool.instructure.com`).
2. Install Ollama and pull the two models (see Machine notes).
3. Optional: write a few lines in `profile.md` about your AI engineering work, so the
   report can rank material against it.

## Usage once built

```bash
cd ~/Dev/canvas-rag
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env              # add CANVAS_BASE_URL + CANVAS_TOKEN
python -m canvas_rag status
python -m canvas_rag sync
python -m canvas_rag index
python -m canvas_rag report       # → reports/relevance_<date>.md
python -m canvas_rag ask "which courses covered vector databases?"
```

## Known limits

- Scanned PDFs without a text layer get no text (OCR could be a later addition).
- Videos, external tool (LTI) content and linked external websites aren't pulled.
- An 8B local model judges relevance less precisely than a large hosted model.
  The two-stage scoring and editable topics help make up for that.
- Your Canvas token gives full account access, so it stays only in `.env`, which is gitignored.
