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

Guest sessions reset on refresh. Sign in before uploading to keep documents and chats. React loads signed-in documents and saved messages together on startup. It restores the selected PDF from sessionStorage if that ID still exists and filters messages by document ID. **All documents** has its own history. Source badges show filenames and pages. The original PDF is not retained for viewing.

To test persistence, select **All documents**, ask about employee notice, then refresh. Verify the earlier exchange and citation reappear. Ask “What about contractors?” and check for 14 days with contractor.pdf, page 1. Then select sample.pdf alone and ask for contractor notice. Expect no supported contractor answer and no contractor citation.

## How the sidebar gets its data

1. App loads the document list through the Axios service. Vite forwards /api/documents to FastAPI on 127.0.0.1:8000 as /documents.
2. FileUpload checks the file selection and calls the parent callback. The server independently checks uploaded bytes.
3. POST /api/upload waits for extraction, embedding and storage. A duplicate returns its existing ID.
4. GET /api/documents refreshes the list. React selects the returned ID and derives the header from that record.

## Diagnosing a spinner

Inspect both requests in the browser Network panel. If the POST is pending, check the FastAPI terminal for indexing progress. If the POST succeeded but the GET failed, reload the list before retrying the upload. Both requests share one UI error handler. An upload warning alone cannot tell you which request failed.

Axios applies a 120-second timeout to each request. The server can continue indexing after the browser stops waiting. Keep both development servers running and avoid starting a second Uvicorn process on the same port.

Run `npm run lint` and `npm run build` before publishing. For Vercel, select `frontend` as the root, Vite as the preset and `dist` as the output. Set `VITE_API_URL` to the HTTPS Render origin without an `/api` suffix. Leave it unset locally for the Vite proxy. Keep all credentials out of Vite environment variables.
