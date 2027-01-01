# DocMind AI document interface

Start [FastAPI and MongoDB](../README.md#run-the-fastapi-server) first. In a separate terminal, run these commands from the repository root.

```powershell
cd frontend
npm ci
npm run dev
```

Open the local URL Vite prints. Select a PDF or drop one onto the sidebar. The app selects the indexed document after refreshing the list. Choose **All documents** to clear the selection. The current interface supports uploads and selection. Use Swagger for questions until the chat controls are connected.

## How the sidebar gets its data

1. App loads the document list through the Axios service. Vite forwards /api/documents to FastAPI on 127.0.0.1:8000 as /documents.
2. FileUpload checks the file selection and calls the parent callback. The server independently checks uploaded bytes.
3. POST /api/upload waits for extraction, embedding and storage. A duplicate returns its existing ID.
4. GET /api/documents refreshes the list. React selects the returned ID and derives the header from that record.

## Diagnosing a spinner

Inspect both requests in the browser Network panel. If the POST is pending, check the FastAPI terminal for indexing progress. If the POST succeeded but the GET failed, reload the list before retrying the upload. Both requests share one UI error handler. An upload warning alone cannot tell you which request failed.

Axios applies a 120-second timeout to each request. The server can continue indexing after the browser stops waiting. Keep both development servers running and avoid starting a second Uvicorn process on the same port.

Run `npm run lint` and `npm run build` before publishing. The development proxy requires equivalent API routing when deployed. Keep Gemini and MongoDB credentials on the backend.
