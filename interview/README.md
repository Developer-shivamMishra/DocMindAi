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
