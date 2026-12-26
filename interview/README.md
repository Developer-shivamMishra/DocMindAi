# DocMind AI interview questions

Use the questions to practice explaining a decision, the risk it addresses and how you would test it.

## Python environment and dependencies

### 1. Why choose Python for a project when you already know Node.js?

I wanted direct access to PyMuPDF for PDF extraction and a Python pipeline for later retrieval experiments. The first useful test was whether I could read the correct page and preserve blank pages. A React client can still talk to a Python API over HTTP.

### 2. What problem does a virtual environment solve?

Two projects may require different versions of the same library. A virtual environment gives each project a separate package directory and Python entry point. Upgrading DocMind's packages then leaves the other project's environment alone.

### 3. How do pip and venv differ?

`venv` creates the environment. `pip` installs and manages packages for a Python interpreter. I use `python -m pip` so the interpreter running my program also runs the package manager.

### 4. What does `python -m venv .venv` do?

Python runs its built-in `venv` module as a program. The final argument names the directory to create. On Windows, the environment's Python executable is under `.venv\Scripts`.

### 5. What changes when you activate the environment?

The activation script puts the environment's executable directory near the front of the current shell's `PATH`. I check `python -c "import sys; print(sys.executable)"` to see which Python actually runs.

### 6. Is activation required? What happens when you deactivate?

I can run `.\.venv\Scripts\python.exe` directly without activating. Deactivation restores the shell environment and leaves installed packages in place.

### 7. Why might an import fail after pip says installation succeeded?

I may have installed the package for a different interpreter. I compare the path from `python -m pip --version` with `sys.executable` and check the interpreter selected in my editor.

### 8. How do you recreate the project's dependencies?

I create a fresh environment using a compatible Python version, install with `python -m pip install -r requirements.txt`, then run `python -m pip check` and a real import test. The dependency check alone cannot guarantee the loader works.

### 9. How do `pip list` and `pip freeze` differ?

`pip list` gives a human-readable inventory. `pip freeze` writes installed versions in requirements format and can include indirect dependencies. A snapshot can also capture unrelated packages, so I review it before committing.

### 10. Why exclude the virtual environment and PDFs from Git?

The environment contains generated files and machine-specific paths. Uploaded documents can contain private information. The repository keeps setup instructions and a description of a synthetic test document so another developer can reproduce the test.

### 11. How is a virtual environment different from Docker?

A virtual environment isolates Python packages. A container can also package operating-system libraries and isolate processes. That distinction matters if a later OCR engine requires a system executable.

### 12. How would you debug a loader that works only on your laptop?

I would compare Python versions, installed packages, the working directory and the exact test PDF. Then I would reproduce the failure in a fresh environment. A missing local PDF and a missing Python package require different fixes.

## PDF loading and metadata

### 13. Why use PyMuPDF for this loader?

It gives me the page count, document metadata and direct access to each page. I can first inspect a document using a few calls. If I need precise highlights later, the same library can return word coordinates.

### 14. What does the context manager do?

After opening the document, Python calls `__enter__()` and binds the result to `doc`. When execution leaves the block, Python calls `__exit__()` even if processing raised an exception. PyMuPDF uses that opportunity to close the document.

### 15. Why close a PDF explicitly when Python has garbage collection?

Garbage collection does not give me a reliable deadline for releasing a file handle. Putting the document in a `with` block makes its lifetime clear and avoids keeping files open across requests.

### 16. What happens if the document is missing or corrupt?

The current script lets the exception propagate. I would test a nonexistent path and a file containing invalid PDF bytes separately. A caller should be able to distinguish both failures from a valid document with an empty page.

### 17. Can you use the title in the metadata as a document ID?

No. Titles can be missing, duplicated or edited. I would generate a stable document ID at upload, keep the title for display and associate each page with that ID.

## Text extraction and retrieval

### 18. Walk me through the ingestion pipeline. Which parts have you implemented?

The loader opens a PDF, iterates over its pages and extracts text. It strips surrounding whitespace, converts the page index to a one-based number and prints the result. For retrieval-augmented generation (RAG), I would next save page records, split them into passages and index each passage with its document and page IDs. At query time, the system could retrieve evidence and trace an answer back to the original page. The current script ends at extraction.

### 19. Why extract each page separately?

Page boundaries tell me where evidence came from. If the same sentence occurs on pages 2 and 20, searching the whole PDF for that sentence after answering can point to the wrong occurrence. I would carry the source page alongside the passage throughout retrieval. A useful test is whether inserting a blank page before the evidence shifts the reported page by exactly one.

### 20. What if a paragraph starts on page 5 and ends on page 6?

A passage from page 5 could contain a rule while page 6 contains its exception. I would keep page boundaries for citations, then compare retrieving adjacent passages with indexing a passage that spans both pages. The first option adds context at query time. The second adds overlapping text to the index. I would check whether the answer includes the exception and cites both pages.

### 21. How would you process a 500-page document with 20 scanned pages?

I would extract embedded text first and inspect pages where text is missing or unusually sparse. An empty result can mean a blank page, an image-only scan or an extraction failure. I would check the rendered page for visible content before running optical character recognition (OCR) on likely scans. I would preserve the original page number, record how the text was extracted and verify important numbers against the page image.

### 22. Does extracted text always follow the visual reading order?

No. A PDF can place words using coordinates in an order that interleaves two columns. I would compare the output with the rendered page, try `get_text("text", sort=True)` and inspect word or block coordinates for difficult layouts. A good test includes a two-column document and a table where each number must stay paired with its row label.

### 23. How would you debug an incorrect answer in a RAG application?

Suppose the system answers **3 days** when the document says **30 days**. I would trace the number through the pipeline and find where it first changed or disappeared.

| Check | What to inspect |
| --- | --- |
| Source | Read the original page and confirm the document version. |
| Extraction | Compare the extracted number with the visible number. |
| Chunking | Check that the number, unit and relevant condition remain together. |
| Indexing | Confirm that the indexed text and embedding correspond to the current passage. |
| Retrieval | Check whether the correct passage appears among the top results for this document. |
| Prompt | Verify that the passage actually reached the model without truncation. |
| Generation | Compare the answer against the supplied passages. |
| Citation | Open the cited page and check that it supports the claim. |

I would add the failing question and its expected evidence to a regression test before changing the responsible component.

### 24. Is every incorrect answer a hallucination?

No. If extraction loses the zero in **30** and the model repeats **3**, the model followed the supplied text but the answer contradicts the original page. If the model receives **30** and invents **3**, the answer conflicts with its evidence. Those cases need separate checks for extraction accuracy and answer faithfulness.
