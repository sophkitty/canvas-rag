# Build Guide: Canvas RAG Bot (hand-built)

You write every line. This guide tells you **what** to build and **why**, plus how to
check it works. It deliberately leaves out the **how**. [PLAN.md](PLAN.md) holds the
overall design; this file is the route through it.

Each milestone has:
- **Goal:** what exists when you're done.
- **Learn:** the concepts you'll pick up.
- **Build:** the tasks, in order.
- **Done when:** checks you can run yourself.
- **Hints:** open one only when you're stuck. Each hint gives away more than the one before.

Work in order. Each milestone runs end-to-end on its own before you move to the next.

---

## Milestone 0: Project setup (≈30 min)

**Goal:** an empty project that runs, plus your environment set up.

**Learn:** virtual environments, `.env` secrets, project layout, `python -m package`.

**Build**
1. Create `.venv`, activate it, and upgrade pip.
2. Create `requirements.txt`. Start with `requests` and `python-dotenv`, and add
   libraries only when a milestone needs them.
3. Create the `canvas_rag/` package with an `__init__.py` and a `__main__.py` that prints "hello".
4. Write `.env.example` and `.gitignore`. `.env`, `data/` and `.venv/` must be ignored.
5. Run `git init` and make your first commit.
6. Install Ollama (https://ollama.com/download) and pull `llama3.1:8b` and `nomic-embed-text`.

**Done when**
- `python -m canvas_rag` prints hello.
- `git status` doesn't show `.env`.
- `ollama run llama3.1:8b "hi"` replies.

<details><summary>Hint</summary>

`python -m canvas_rag` runs `canvas_rag/__main__.py`. Load `.env` once, in a
`config.py`, and import your settings from there everywhere else.
</details>

---

## Milestone 1: Talk to Canvas (≈2–3 h)

**Goal:** `python -m canvas_rag courses` lists your courses.

**Learn:** REST APIs, bearer-token auth, pagination with `Link` headers, HTTP status codes.

**Build**
1. Create a Canvas token (Account → Settings → New Access Token) and put it in `.env`.
2. Before writing any Python, try the API with `curl`:
   `GET <base>/api/v1/users/self` with the header `Authorization: Bearer <token>`.
3. Write a small `CanvasClient` class that holds a `requests.Session` with the auth header set.
4. Add a `paginate(path, params)` method that yields every item across all pages.
5. List courses with `state[]=available` and `state[]=completed`. Skip entries that have no `name`.
6. Add basic CLI commands with `argparse` subcommands.

**Done when**
- The output includes your past courses as well as current ones.
- A wrong token gives a clear "token invalid" message, not a stack trace.
- With `per_page=2`, you still get every course, which proves pagination works.

**Read:** Canvas API docs on Pagination, plus the Courses endpoint
(canvas.instructure.com/doc/api).

<details><summary>Hint 1</summary>

Canvas puts the next page's URL in the `Link` response header. `requests` parses that
header for you: look at `response.links`.
</details>
<details><summary>Hint 2</summary>

After the first request, the `next` URL already contains the query parameters. Don't
send `params` again on later requests.
</details>

---

## Milestone 2: Download course content (≈3–4 h)

**Goal:** `sync` fills `data/raw/<course>/` with files plus a `manifest.json`.

**Learn:** working through API permission limits, streaming downloads, idempotent sync,
designing your own metadata.

**Build**
1. For one course, fetch its files, pages (list, then each page's body), assignments,
   syllabus and modules (with their items).
2. Expect 401/403 errors on some endpoints, because students often can't see a course's
   Files tab. Catch those, log them and carry on. Use the module items as a fallback.
3. Download only supported file types, and skip anything over 50 MB.
4. Design your manifest entry schema: which fields will the index and report need later?
   (See PLAN.md.)
5. Make the sync incremental: skip anything whose `updated_at` hasn't changed.
6. Extend the sync from one course to all courses, and add a `--course` filter.

**Done when**
- Running `sync` twice in a row downloads nothing the second time.
- A course with a forbidden Files tab still has its module files.
- Every manifest entry links back to a real Canvas URL.

<details><summary>Hint 1</summary>

A module item of type `File` has a `content_id`. That's the file id you can fetch
with `/courses/:id/files/:file_id`.
</details>
<details><summary>Hint 2</summary>

Stream the download to a `.part` file, then rename it to the final name. That way an
interrupted download never leaves a half-written file behind.
</details>

---

## Milestone 3: Extract text and chunk it (≈2–3 h)

**Goal:** a function that turns any downloaded document into clean text chunks.

**Learn:** parsing file formats (PDF/DOCX/PPTX/HTML/ipynb), chunking strategy, **your
first unit tests**.

**Build**
1. Add `pytest`. Write the tests for `chunk_text` **first**: chunk size, overlap,
   empty input, and input shorter than one chunk.
2. Implement `chunk_text` until those tests pass.
3. Write `extract_text(path)`: one branch per file type, and it returns `""` on failure
   instead of crashing.
4. Test each extractor on a small sample file you put in `tests/fixtures/`.
5. Cache the extracted text in `data/text/`, so you only re-parse a file when it changes.

**Done when**
- `pytest` passes.
- Printing the chunks of a real lecture PDF gives readable text.
- A scanned PDF is reported as "no text" and doesn't crash anything.

**Think about:** why have chunks overlap at all? What goes wrong if they're too big
for retrieval, or too small? Write your answer as a comment. We'll check it against
real results in Milestone 5.

<details><summary>Hint</summary>

For `.pptx` files, speaker notes often hold more explanation than the slides.
Look at `slide.notes_slide`.
</details>

---

## Milestone 4: Embeddings and the index (≈3 h)

**Goal:** `index` stores a vector for every chunk. `search "query"` returns the most similar chunks.

**Learn:** what embeddings are, cosine similarity, normalization, caching by content
hash, numpy matrix operations.

**Build**
1. In a Python REPL, call Ollama's `/api/embed` by hand. Look at the vector: how long
   is it, and what range are the numbers in?
2. Write `embed(texts) -> np.ndarray` that sends the texts in batches.
3. Build the index: a chunk list (JSONL) plus an embeddings matrix (`.npy`), with the
   rows in the same order.
4. Search: embed the query, then do a single matrix multiply and take the top-k.
5. Cache: key each chunk on a hash of its text and the model name, so re-indexing
   only embeds new or changed chunks.

**Done when**
- `search "gradient descent"` returns chunks from the course you'd expect.
- Re-running `index` with nothing changed finishes in seconds.
- You can explain why normalizing the vectors turns cosine similarity into a plain
  dot product.

<details><summary>Hint 1</summary>

`nomic-embed-text` works better with prefixes: `search_document: ` before each chunk
and `search_query: ` before each query.
</details>
<details><summary>Hint 2</summary>

If `E` is an (n×d) matrix of normalized rows and `q` is a normalized vector of length d,
then `E @ q` gives all n similarities at once. `np.argsort` does the ranking.
</details>

---

## Milestone 5: `ask`, your first RAG loop (≈2 h)

**Goal:** you ask a question and get an answer that cites Canvas sources.

**Learn:** prompt construction, grounding answers in retrieved text, citations, and
spotting hallucination.

**Build**
1. Retrieve the top-k chunks and number them `[1]..[k]`.
2. Write a prompt: answer only from the sources, cite them, and say "not found" when
   the sources don't contain the answer.
3. Call Ollama's `/api/chat`, then print the answer followed by the source list.
4. Optionally, stream the answer as it's generated.

**Done when**
- A question your courses cover gets a cited answer.
- A question they don't cover gets "not found", not an invented answer.
- You've tried k = 3, 6 and 12, and written down which worked best and why.

---

## Milestone 6: The relevance report, the main goal (≈4–5 h)

**Goal:** `report` writes `reports/relevance_<date>.md` and `.csv`, which rank your
material for AI engineering.

**Learn:** two-stage ranking (cheap recall, then expensive precision), LLM-as-judge,
getting structured JSON output, caching, report design.

**Build**
1. Write `topics.json` with names and one-line descriptions. Optionally fill in
   `profile.md` about your own work.
2. **Stage 1:** embed the topics, then score every document against every topic using
   its best-matching chunks. Print the top 20 and check whether they look right.
3. **Stage 2:** for the top N documents, ask the LLM for JSON
   `{relevance, topics, summary, why}`. Validate the response, and handle bad JSON.
4. Cache the judgments, keyed on document, `updated_at`, model and topics.
5. Write the report: per-course summary → High → Medium → Low → By topic. Add a `--no-llm` mode.

**Done when**
- Admin-only content (syllabus logistics, due dates) scores low.
- Re-running the report after one new document only judges that one document.
- You disagree with the ranking somewhere, figure out which stage caused it, and adjust
  either the topics or the prompt.

<details><summary>Hint 1</summary>

Ollama's `/api/chat` accepts `"format": "json"`. Small models still slip up sometimes,
so always use `try/except` around `json.loads`, and clamp the score to 0–10.
</details>
<details><summary>Hint 2</summary>

Raw cosine scores, roughly 0.3–0.7, are only useful for ranking, not as absolute
values. That's exactly why Stage 2 exists.
</details>

---

## Milestone 7: Polish (optional)

- A `status` command that checks Canvas, Ollama and the models, and shows counts.
- A README written for someone else to set up and run the project.
- Stretch goals: OCR for scanned PDFs, a Streamlit UI, re-ranking, hybrid BM25 plus
  embedding search, or an eval set of 10 questions with known answers.

---

## How to use Claude while you build

Ask for whichever of these you need. Claude won't write your implementation unless you
explicitly ask it to.

| Say | You get |
|---|---|
| "hint for M2" | A nudge in the right direction, not code |
| "explain cosine similarity" | The concept, with a tiny generic example |
| "review canvas_sync.py" | Feedback on bugs, design and edge cases. You make the fixes. |
| "why does this error happen?" | Help debugging: reading the traceback and asking the right questions |
| "quiz me on M4" | Questions that check you really understand it |
| "show me" | Claude will write that one piece (your call) |

Commit at the end of every milestone, with the message `M<n>: <what works>`.
