# DocMind AI

DocMind AI compares a question with two passages using Gemini embeddings and cosine similarity. The first passage comes from a local PDF. The second is a sentence about cafeteria hours, included to check whether a change of question reverses the ranking.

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

## Compare a query with two passages

Create a [Gemini API key](https://aistudio.google.com/apikey) and set `GEMINI_API_KEY` in your shell or in the ignored file `backend/.env`. Keep the key out of source control. Example file with a placeholder

```dotenv
GEMINI_API_KEY=replace_with_your_key
```

Each run makes three requests to Google. It sends the first nonempty PDF chunk, the question and the cafeteria sentence separately. Use the synthetic sample above. To inspect extraction and chunking offline, skip to [Compare chunk boundaries](#compare-chunk-boundaries).

With the virtual environment active, run `python main.py` from `backend` or `python backend/main.py` from the project root. The entry point locates the sample relative to `main.py`.

The program requests 768 dimensions for each input and computes both cosine scores locally with NumPy. Change `question` in `backend/main.py` between runs to test these cases.

| Question | Expected behavior |
| --- | --- |
| How far in advance must I tell my employer I'm quitting? | The notice policy should score higher. |
| When can I get lunch at the office? | The cafeteria passage should score higher. |
| What is the capital of Japan? | Neither passage supports an answer, even though one may score higher. |

Compare the order of the scores. Cosine similarity measures direction and does not express the probability that an answer is correct. The demo uses only the first chunk and does not persist vectors or generate answers.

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
