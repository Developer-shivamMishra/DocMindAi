# DocMind AI

The PDF loader opens a local document with PyMuPDF and prints its page count and embedded metadata.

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

From `backend`, run `python pdf_loader.py`. Check that the page count is 2. The metadata fields depend on the application that created the PDF.
