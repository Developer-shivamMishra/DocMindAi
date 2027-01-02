import { useEffect, useState } from "react";
import {
  getDocuments,
  uploadDocument,
  askQuestion,
  getMessages,
} from "./services/api";
import { LoaderCircle } from "lucide-react";
import Sidebar from "./components/Sidebar";
import ChatWindow from "./components/ChatWindow";
import ThemeToggle from "./components/ThemeToggle";

const App = () => {
  const [documents, setDocuments] = useState([]);

  const [selectedDocument, setSelectedDocument] = useState(null);

  const [uploading, setUploading] = useState(false);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");
  const [messages, setMessages] = useState([]);
  const [thinking, setThinking] = useState(false);
  const [locked, setLocked] = useState(false);

  useEffect(() => {
    if (locked) return;
    let ignore = false;

    const loadDocuments = async () => {
      try {
        const [documentData, messageData] = await Promise.all([
          getDocuments(),
          getMessages(),
        ]);

        if (!ignore) {
          setDocuments(documentData);

          setMessages(messageData);

          const savedDocument = localStorage.getItem("selectedDocument");

          const documentExists = documentData.some(
            (doc) => doc.document_id === savedDocument,
          );

          if (documentExists) {
            setSelectedDocument(savedDocument);
          }
        }
      } catch (err) {
        if (ignore) return;
        if (err.response?.status === 401) {
          const triedKey = sessionStorage.getItem("docmind-access");
          sessionStorage.removeItem("docmind-access");
          setError(triedKey ? "Invalid access key. Try again." : "");
          setLocked(true);
        } else {
          setError("Unable to load documents or chat history.");
        }
      } finally {
        if (!ignore) {
          setLoading(false);
        }
      }
    };

    loadDocuments();

    return () => {
      ignore = true;
    };
  }, [locked]);

  const handleDocumentSelect = (documentId) => {
    if (thinking || documentId === selectedDocument) {
      return;
    }

    setSelectedDocument(documentId);

    if (documentId) {
      localStorage.setItem("selectedDocument", documentId);
    } else {
      localStorage.removeItem("selectedDocument");
    }
    setError("");
  };

  const handleUpload = async (file) => {
    if (thinking) return;
    try {
      setUploading(true);
      setError("");

      const result = await uploadDocument(file);
      const uploadDocuments = await getDocuments();

      setDocuments(uploadDocuments);
      handleDocumentSelect(result.document_id);
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string" ? detail : "Unable to upload document.",
      );
    } finally {
      setUploading(false);
    }
  };

  const handleSend = async (question) => {
    if (thinking || uploading || documents.length === 0) {
      return false;
    }

    const userMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: question,
      documentId: selectedDocument,
    };

    setMessages((prev) => [...prev, userMessage]);
    setThinking(true);
    setError("");

    try {
      const response = await askQuestion(question, selectedDocument);

      const assistantMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.answer,
        sources: response.sources || [],
        documentId: selectedDocument,
      };

      setMessages((prev) => [...prev, assistantMessage]);
      return true;
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string" ? detail : "Unable to generate an answer.",
      );

      setMessages((prev) => prev.filter((msg) => msg.id !== userMessage.id));

      return false;
    } finally {
      setThinking(false);
    }
  };

  const activeDocument = documents.find(
    (doc) => doc.document_id === selectedDocument,
  );

  const activeMessages = messages.filter(
    (message) => message.documentId === selectedDocument,
  );

  if (locked) {
    return (
      <main className="grid min-h-screen place-items-center bg-canvas p-6">
        <form className="w-full max-w-sm space-y-4 rounded-2xl border border-line bg-surface p-6"
          onSubmit={(event) => {
            event.preventDefault();
            const key = event.currentTarget.elements.accessKeyInput.value.trim();
            if (!key) return;
            sessionStorage.setItem("docmind-access", key);
            setError("");
            setLoading(true);
            setLocked(false);
          }}>
          <h1 className="text-xl font-semibold">DocMind AI</h1>
          <label className="block" htmlFor="accessKeyInput">Workspace access key</label>
          <input className="w-full rounded-lg border border-line p-3" id="accessKeyInput"
            name="accessKeyInput" type="password" autoComplete="current-password" required />
          {error && <p role="alert" className="text-danger">{error}</p>}
          <button className="w-full rounded-lg bg-accent p-3 text-canvas">Open workspace</button>
        </form>
      </main>
    );
  }

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <LoaderCircle size={32} className="animate-spin text-accent" />
      </div>
    );
  }

  return (
    <div className="flex h-screen overflow-hidden bg-canvas">
      <Sidebar
        documents={documents}
        selectedDocument={selectedDocument}
        onSelect={handleDocumentSelect}
        onUpload={handleUpload}
        uploading={uploading}
      />

      <main className="flex flex-1 flex-col min-w-0">
        {/* Header */}

        <header className="flex items-center justify-between gap-3 border-b border-line bg-surface px-6 py-5">
          <div className="min-w-0">
            <h2 className="truncate font-semibold">
              {activeDocument?.filename || "All documents"}
            </h2>
            <p className="mt-1 text-xs text-muted">
              {activeDocument
                ? "Searching selected document"
                : "Searching across all documents"}
            </p>
          </div>
          <ThemeToggle />
        </header>

        {/* Error message */}

        {error && (
          <div
            role="alert"
            className="mx-6 mt-4 rounded-lg bg-danger-bg p-4 text-sm text-danger"
          >
            {error}
          </div>
        )}

        <ChatWindow
          messages={activeMessages}
          onSend={handleSend}
          thinking={thinking}
          disabled={documents.length === 0 || uploading}
        />
      </main>
    </div>
  );
};

export default App;
