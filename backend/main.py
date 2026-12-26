from pathlib import  Path
from pprint import pprint

import  pymupdf

from pdf_loader import  load_pdf

def main():
    file_path = Path(__file__).parent / "documents" / "sample.pdf"

    try:
        pages = load_pdf(str(file_path))

    except pymupdf.FileNotFoundError:
        print(f"File not found : {file_path}")
        return

    except pymupdf.FileDataError:
        print(f"Empty or damaged PDF : {file_path.name}")
        return
    except ValueError as error:
        print(error)
        return

    print(f"Total pages  {len(pages)}")
    pprint(pages,sort_dicts=False)

if __name__ == "__main__":
    main()