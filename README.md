# DocMind AI

The PDF loader uses PyMuPDF to return one record per page. Each record contains the page's position in the PDF, its text, the source filename and a flag for pages with no extractable text.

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

## Run the loader

With the virtual environment active, run `python main.py` from `backend` or `python backend/main.py` from the project root. The entry point locates the sample relative to `main.py`.

Expected output for the test document

```text
Total pages  2
[{'page_number': 1,
  'text': 'Notice period\n'
          'Employees must provide 30 days of written notice before resigning.',
  'source': 'sample.pdf',
  'needs_ocr': False},
 {'page_number': 2, 'text': '', 'source': 'sample.pdf', 'needs_ocr': True}]
```

## Use the loader in Python

From the backend, import `load_pdf` from `pdf_loader` and pass it a file path. The function opens that path, numbers pages from 1 and trims whitespace around each page's text. It preserves empty pages with `text=""` and `needs_ocr=True`. A blank page and a scan without a text layer can both set this flag. The loader does not perform OCR.

The command-line entry point reports missing, empty, damaged, password-protected and unsupported documents. It prints a message and returns, so callers that need to distinguish failures programmatically should call `load_pdf` directly.
