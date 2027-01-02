# DocMind AI

DocMind AI answers questions about PDFs through a [React chat interface](frontend/README.md), FastAPI or an interactive Python prompt. Qdrant stores searchable passages across restarts. Gemini uses retrieved text to draft an answer, and Python resolves citations to filenames and page numbers. A separate NumPy demo shows the retrieved passages directly.

[React upload interface](frontend/README.md) · [Engineering interview questions and answers](interview/README.md) · [RAG study notes](#how-an-answer-reaches-the-terminal) · [Troubleshooting](#diagnosing-an-answer)

## Set up on Windows

Run these commands from the project root in PowerShell. The development environment uses Python 3.13.2.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -c "import pymupdf; print(pymupdf.__version__)"
```

## Prepare a local test PDF

Create a two-page document in a word processor. Put the following text on page 1, insert a page break, and leave page 2 blank.

> Notice period
>
> Employees must provide 30 days of written notice before resigning.

Export both pages as a PDF. Verify that the viewer shows two pages and that the first page has selectable text. Save it as `backend/documents/sample.pdf`, creating the folder if needed. Git ignores PDFs, local environments and secrets.

## Search the sample

Create a [Gemini API key](https://aistudio.google.com/apikey) and set `GEMINI_API_KEY` in your shell or in the ignored file `backend/.env`. Keep the key out of source control. Example file with a placeholder

```dotenv
GEMINI_API_KEY=replace_with_your_key
```

**Data sent to Google** includes text that needs embedding and each submitted question. The API and Qdrant CLI also send retrieved passages for answer generation, even when they reuse stored embeddings. Use the two synthetic policies in this guide. For a local exercise without API requests, skip to [Compare chunk boundaries](#compare-chunk-boundaries).

## Persistent search with Qdrant

Alongside `backend/documents/sample.pdf`, save a text-based PDF named `contractor.pdf` containing the following sentence.

> Contractors must give 14 days of written notice to end a contract.

From `backend`, run `python vector_store.py`. Ask “How much notice should I give?” and select `employee` for the 30-day policy, `contractor` for the 14-day policy or `all` for both. Type `exit` at the question prompt and restart to check reuse. The default chunk settings produce one chunk per short policy. The CLI prints one summary per document.

| Run with the sample | Total | New | Reused |
| --- | ---: | ---: | ---: |
| Empty collection | 1 | 1 | 0 |
| Unchanged document | 1 | 0 | 1 |

The program parses both PDFs on every start. Each point ID comes from the document ID, page number, chunk number and text. Only missing IDs trigger a document embedding request and an upsert. Asking a question still requires a query embedding.

The local collection `docmind_gemini2_768_v1` uses 768-dimensional vectors and cosine distance. Qdrant ranks current chunks from the selected documents and returns up to three matches without a minimum score. Both policies may appear for an unrelated question when searching `all`.

Obsolete points remain on disk but the current ID filter excludes them. The ignored `backend/.qdrant/` folder contains passage text and vectors. Close the running script before opening that local store in another process.

## Run the FastAPI server

FastAPI uses MongoDB Atlas for documents, messages and vector retrieval. The standalone CLI and migration script still use local Qdrant. Configure these values in `backend/.env` for development. Keep secrets out of Git.

```dotenv
MONGODB_URI=<Atlas connection string>
MONGODB_DB=docmind_ai
GEMINI_API_KEY=<Gemini key>
```

From `backend` with the virtual environment active, run

```powershell
python -m uvicorn api:app --reload
```

Open [Swagger UI](http://127.0.0.1:8000/docs) locally for the API schema. The Atlas collection `chunks` needs a vector index named `vector_index1` on `embedding` (768 dimensions, cosine) and filter fields `document_id` and `_id`.

The Render Blueprint in `render.yaml` uses `backend/requirements-render.txt`. Supply the Atlas URI, Gemini key and `FRONTEND_URL` (exact Vercel origin). Allow the service outbound IPs in Atlas. Guest mode keeps extracted text, vectors and recent context in a bounded, single-process memory cache. Refreshing starts a new workspace. The cache expires after 15 minutes of inactivity and can be evicted earlier under load. Sign in or register for a separate, persistent account. Guest uploads and old shared records remain separate. API clients send an Authorization header with Guest and a random 64-character lowercase hexadecimal secret, or Bearer and the token from /auth/login. Sessions expire after seven days. Only signed-in users persist new documents and chats in Atlas. Guest requests still use Gemini for embeddings and answers.

1. Use **POST /upload** with multipart field `file` once per sample PDF. The API accepts text PDFs up to 10 MiB and retains passages and metadata without saving the original file.
2. Check **GET /documents** for IDs and page and chunk counts. Uploading identical bytes reuses the original record.
3. Use **POST /ask** with the JSON below. Include a 64-character `document_id` alongside the question to restrict retrieval to one PDF.

```json
{
  "question": "Compare employee and contractor notice periods."
}
```

A successful response includes both policies. Wording and citation order may vary.

```json
{
  "answer": "Contractors must give 14 days of written notice to end a contract. Employees must provide 30 days of written notice before resigning.",
  "sources": [
    {"source": "contractor.pdf", "page_number": 1},
    {"source": "sample.pdf", "page_number": 1}
  ]
}
```

| Check | Expected result |
| --- | --- |
| GET /health | 200 confirms the process responds. It does not test Gemini. |
| GET /ready | 200 when MongoDB answers a ping. A PyMongo failure during the check returns 503. |
| POST /ask without document_id | Searches all uploaded documents. An empty selection returns 404. |
| GET /messages | Returns saved questions and answers in chronological order with document IDs and citations. |
| Malformed document ID, extra field or question outside 3–1,000 characters after trimming | 422 before the handler calls the embedding service. |
| Insufficient evidence | 200 with a fallback answer and empty sources. |
| Gemini server error during search or generation | 503 with a message in `detail`. |

### MongoDB connection and readiness

[database.py](backend/database.py) creates a PyMongo client with a five-second server selection timeout. FastAPI pings MongoDB before preparing the collection for uploads. If that initial ping fails, startup stops and the clients close. After startup, [GET /ready](http://127.0.0.1:8000/ready) performs a fresh ping. In Swagger UI select **Try it out → Execute** and read **Server response**. The static example under **Responses** does not run the check.

| Python expression | Role |
| --- | --- |
| `MongoClient(uri)` | Manages the connection pool for one application process. |
| `mongo_client[db_name]` | Selects a database handle, like `client.db(name)` in the Node.js driver. |
| `Depends(get_database)` | Supplies the handle stored on `app.state` to a route. |
| `db.command("ping")` | Checks server responsiveness. A successful ping does not verify write access. |

The readiness check pings MongoDB. It does not test the Atlas vector index or Gemini.

[MongoDB interview questions](interview/README.md#mongodb-and-pymongo)

### FastAPI for Express developers

| Express concept | DocMind AI implementation |
| --- | --- |
| Server entry point | Uvicorn imports the `app` object from [api.py](backend/api.py). |
| Connect before listening | Lifespan opens Qdrant and ensures the collection exists. Indexing runs during upload. |
| `app.locals` | `app.state` holds database clients. MongoDB supplies active chunk IDs. Shutdown closes the clients in `finally`. |
| Validated `req.body` | Pydantic parses JSON into `QuestionRequest`. The separate `Request` object provides HTTP and application context. |
| Supplying a service to a handler | `Depends(get_store)` resolves the shared resources for each request. It does not re-index PDFs. |
| `res.status(503).json(...)` | Raising `HTTPException` stops the route and produces an HTTP error response. |

The synchronous handler runs in a thread pool because the current embedding and generation clients block while waiting for responses. The document selector filters retrieval. A future multi-user version must enforce permissions separately.

[FastAPI interview questions](interview/README.md#fastapi-and-request-validation) · [Lifecycle and dependencies](interview/README.md#application-lifecycle-and-dependencies)

## How an answer reaches the terminal

Ask “How do employee and contractor notice periods differ?” and choose `all`. A supported answer should distinguish **30 days for employees** from **14 days for contractors** and cite page 1 of each PDF.

| Operation | What happens in DocMind AI | Why it matters |
| --- | --- | --- |
| Extract | [PDF loader](backend/pdf_loader.py) keeps page numbers and flags pages without text. | A citation can point back to the original page. A scanned page may need OCR. |
| Split | [Chunker](backend/chunker.py) keeps each passage within one page. | Smaller passages narrow the search, but splitting a rule from its exception can change its meaning. |
| Embed | [Embeddings](backend/embeddings.py) converts passages and questions into 768 numbers each using `gemini-embedding-2`. | Similar wording is optional. “Quitting” can match “resigning.” |
| Retrieve | [Vector store](backend/vector_store.py) filters by current point IDs and selected policies, then ranks by cosine similarity. | A high score means a passage is close to the query. It can still concern the wrong policy. |
| Generate | [Generation](backend/generation.py) sends the question and numbered passages to `gemini-3.1-flash-lite`. | The model can compare the rules using the actual text. |
| Cite | Python checks the returned IDs and looks up each source and page. | The application controls which files can appear in the citations. |

### Three IDs with different lifetimes

| Identifier | Example | Lifetime |
| --- | --- | --- |
| Document ID | `employee` | Identifies the policy across ingestion runs. |
| Point ID | A deterministic UUID | Repeats when document ID, page, chunk position and text stay the same. |
| Evidence ID | `1` | Identifies a passage only within the current question. A different ranking can assign it to another passage. |

### Following one citation

Suppose the employee passage ranks first. Python keeps the full record under key `1` and sends Gemini only the passage ID and text. One possible structured response is

```json
{
  "answer": "Employees must give 30 days of written notice before resigning.",
  "evidence_ids": [1]
}
```

The Pydantic `Answer` model defines the expected fields and types. Python checks that every cited ID exists, removes repeated IDs in first-seen order and resolves `1` to `sample.pdf`, page 1. A valid citation can still accompany a wrong number. Compare each factual claim with the cited passage.

## Diagnosing an answer

| Symptom | First check |
| --- | --- |
| Only one policy appears in a comparison | Choose `all` and inspect the passages returned by `search_documents` before generation. |
| The answer swaps 14 and 30 days | If both passages are present, check how the generated answer assigns each rule to its group. |
| The assistant declines a maternity leave question | Neither example covers leave. A refusal is appropriate even if Qdrant finds similar text. |
| A supported question gets the fallback | Check for a blank answer, missing citations or an unknown evidence ID. These share the same fallback. |
| Gemini reports 503 | The service reported temporary unavailability. The CLI prompts again after generation retries run out. |

Generation allows two attempts in total for HTTP 500, 502, 503 and 504. The retry adds a wait of 1 to 1.5 seconds plus request time. This policy applies to the generation client. The CLI catches server errors during generation only. Query embedding happens before that handler.

Practice with [grounded answers](interview/README.md#grounded-answers-and-citations) and [API reliability](interview/README.md#api-reliability).

## In-memory comparison with NumPy

With the virtual environment active, run `python main.py` from `backend` or `python backend/main.py` from the project root. The entry point locates the sample relative to `main.py`.

The sample PDF yields one chunk. The program adds two demo passages so you can test ranking. Those passages are separate from the PDF. Start the program once, enter questions at the prompt and type `exit` to quit.

| Question | Expected behavior |
| --- | --- |
| How far in advance must I tell my employer I'm quitting? | Look for the 30-day notice policy on page 1. |
| When can I get lunch at the office? | Look for the cafeteria passage. |
| What is the resignation notice period and when is lunch served? | Check whether the results cover both parts. |
| What is the company privacy policy? | None of the passages supports an answer. Check whether the filter rejects all three. |

### How the in-memory baseline works

`build_index` pairs each chunk with a 768-dimensional Gemini embedding in memory. Each nonempty question requires one new query embedding. NumPy computes cosine similarity against every indexed vector. The CLI keeps scores at or above 0.65, sorts them in descending order and returns at most two results. The underlying `search` function defaults to three.

The cutoff is experimental. An empty result means no passage reached the cutoff. A high score alone cannot establish that a passage answers the question. The program displays retrieved evidence and does not generate an answer.

If the connection fails during a query, repeat the question at the prompt. The index stays in memory. A startup connection failure ends the session, and restarting rebuilds the index.

## Use the loader in Python

From the backend, import `load_pdf` from `pdf_loader` and pass it a file path. The function opens that path, numbers pages from 1 and trims whitespace around each page's text. It preserves empty pages with `text=""` and `needs_ocr=True`. A blank page and a scan without a text layer can both set this flag. The loader does not perform OCR.

The command-line entry point reports missing, empty, damaged, password-protected and unsupported documents. It prints a message and returns, so callers that need to distinguish failures programmatically should call `load_pdf` directly.

## Compare chunk boundaries

From `backend`, try both configurations with the same page records.

```python
from chunker import chunk_pages
from pdf_loader import load_pdf

pages = load_pdf("documents/sample.pdf")
for size, overlap in [(1000, 150), (45, 10)]:
    chunks = chunk_pages(pages, chunk_size=size, chunk_overlap=overlap)
    print(size, overlap, [chunk["text"] for chunk in chunks])
```

With the sample text above, the smaller configuration produces three chunks on page 1.

| Chunk | Text |
| --- | --- |
| 1 | Notice period |
| 2 | Employees must provide 30 days of written |
| 3 | written notice before resigning. |

The word “written” occurs twice because the splitter retains some context. The requested overlap is a target in characters. The actual overlap depends on the available boundaries. Chunk numbers restart at 1 on each page, and no chunk spans pages.
