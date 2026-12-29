# DocMind AI

DocMind AI searches PDF passages from an interactive Python prompt. The Qdrant demo saves chunk embeddings across restarts. A separate NumPy demo provides an in-memory baseline. Both display passages with source and page references.

[Engineering interview questions and answers](interview/README.md)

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

**Data sent to Google** includes text that needs embedding and each submitted question. Use the synthetic sample above. For a local exercise without API requests, skip to [Compare chunk boundaries](#compare-chunk-boundaries).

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
