from pathlib import Path
import pymupdf


def load_pdf(file_path: str,content:bytes | None = None)-> list[dict]:
    source = Path(file_path).name
    pages = []

    if content is None:
        document = pymupdf.open(file_path)
    else:
        document =pymupdf.open(
            stream=content,
            filetype="pdf"
        )
    with document as doc:
            if not doc.is_pdf:
                raise ValueError(f"{source} is not a PDF")

            if doc.needs_pass:
                raise ValueError(f"{source} requires a password")

            for page in doc:
                text = page.get_text().strip()

                pages.append({
                "page_number":page.number + 1,
                "text":text,
                "source":source,
                "needs_ocr":not text
            })
    return pages
