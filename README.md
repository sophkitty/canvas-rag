# canvas-rag

A local command-line tool that pulls your Canvas course material, indexes it, and
ranks which materials are most relevant to AI engineering topics you care about. It
is designed to run fully on your own machine with a local [Ollama](https://ollama.com)
model, so course content never goes to a hosted AI service.

> **Status: early work in progress.** Only the `courses` command works so far. The
> rest of the pipeline is planned but not built yet (see [Roadmap](#roadmap)).

## Requirements

- Python 3.9+
- A Canvas account and a personal access token
- [Ollama](https://ollama.com/download), for the later stages (not needed yet)

## Setup

```bash
git clone https://github.com/sophkitty/canvas-rag.git
cd canvas-rag

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # then fill in your values (see below)
```

### Configuration

Settings are read from a `.env` file in the repo root. Never commit it; it is
already in `.gitignore`.

| Variable          | Example                              | Notes |
|-------------------|--------------------------------------|-------|
| `CANVAS_BASE_URL` | `https://yourschool.instructure.com` | Your school's Canvas address. No trailing slash, no `/api/v1`. |
| `CANVAS_TOKEN`    | `1234~abc...`                        | Canvas → Account → Settings → Approved Integrations → **New Access Token**. |

To check your token before running anything:

```bash
set -a; source .env; set +a
curl -s -H "Authorization: Bearer $CANVAS_TOKEN" "$CANVAS_BASE_URL/api/v1/users/self"
```

You should get JSON with your name in it.

## Usage

Run from the repo root with the virtual environment active:

```bash
python -m canvas_rag courses    # list your Canvas courses
python -m canvas_rag --help     # show available commands
```

## Project layout

```
canvas-rag/
  canvas_rag/
    __main__.py   # entry point and command-line commands
    client.py     # CanvasClient: authenticated session, get, paginated get_all
    config.py     # loads .env and exposes settings
    docs/         # design notes and build guide
  requirements.txt
  .env.example    # template for your .env
```

## Roadmap

The tool is planned as four stages. Each stage reads the files the previous one
wrote, so they can be re-run on their own.

- [x] **courses**: list your Canvas courses
- [ ] **sync**: download course files, pages and assignments to `data/raw/`, re-fetching only what changed
- [ ] **index**: extract text, split it into chunks, and embed them with a local Ollama model
- [ ] **report**: score every document against your topics and write a ranked Markdown + CSV report
- [ ] **ask**: answer questions about your course material, with citations

## Privacy

Course data is stored only on your machine (`data/` and `reports/` are gitignored),
and all AI processing will run locally through Ollama.
