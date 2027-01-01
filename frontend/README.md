# DocMind AI document interface

Start [FastAPI and MongoDB](../README.md#run-the-fastapi-server) first. In a separate terminal, run these commands from the repository root.

```powershell
cd frontend
npm ci
npm run dev
```

Open the local URL Vite prints. Drop a PDF onto the sidebar and wait for indexing. Select a document or choose **All documents**. Enter sends a question and Shift+Enter adds a line. A successful answer clears the input. A failed request leaves the draft available for retry.

## Check a cited answer

Upload both sample policies from the project guide. Select **All documents** and ask “Who has a longer notice period and by how many days?” Expect 30 days for employees, 14 for contractors and a difference of 16 days. Check page 1 of both cited files. Select the employee PDF alone and ask who invented the telephone. Expect an insufficient-evidence response with no sources.

React keeps separate message lists for each PDF and for All documents by filtering the messages in memory. Switching back restores previous messages. Reloading the page clears history. The server receives only the current question and document ID, so follow-ups should name the group and policy explicitly. Source badges show filenames and pages. The original PDF is not retained for viewing.

## How the sidebar gets its data

1. App loads the document list through the Axios service. Vite forwards /api/documents to FastAPI on 127.0.0.1:8000 as /documents.
2. FileUpload checks the file selection and calls the parent callback. The server independently checks uploaded bytes.
3. POST /api/upload waits for extraction, embedding and storage. A duplicate returns its existing ID.
4. GET /api/documents refreshes the list. React selects the returned ID and derives the header from that record.

## Diagnosing a spinner

Inspect both requests in the browser Network panel. If the POST is pending, check the FastAPI terminal for indexing progress. If the POST succeeded but the GET failed, reload the list before retrying the upload. Both requests share one UI error handler. An upload warning alone cannot tell you which request failed.

Axios applies a 120-second timeout to each request. The server can continue indexing after the browser stops waiting. Keep both development servers running and avoid starting a second Uvicorn process on the same port.

Run `npm run lint` and `npm run build` before publishing. The development proxy requires equivalent API routing when deployed. Keep Gemini and MongoDB credentials on the backend.
