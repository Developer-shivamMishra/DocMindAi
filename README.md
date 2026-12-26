# DocMind AI

The PDF loader uses PyMuPDF to print a document's page count and extract its text one page at a time. It numbers pages from 1 and displays a placeholder when a page has no extractable text.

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

From `backend`, run `python pdf_loader.py`. The script resolves `documents/sample.pdf` relative to the working directory.

Expected output for the test document

```text
Total pages : 2

Page 1
Notice period
Employees must provide 30 days of written notice before resigning.

Page 2
[No extractable text]
```

The loader trims whitespace at the start and end of each page. The placeholder only describes the extraction result. A blank page and a scan without a text layer can produce the same output. The script does not perform OCR.
