import AccountMenu from "./components/AccountMenu";
import { useEffect, useState } from "react";
import {
  getDocuments,
  uploadDocument,
  askQuestion,
  getMessages,
  username,
} from "./services/api";
import { LoaderCircle } from "lucide-react";
import Sidebar from "./components/Sidebar";
import ChatWindow from "./components/ChatWindow";
import ThemeToggle from "./components/ThemeToggle";

const App = () => {
  const [documents, setDocuments] = useState([]);

  const [selectedDocument, setSelectedDocument] = useState(null);

  const [uploading, setUploading] = useState(false);

  const [loading, setLoading] = useState(Boolean(username));

  const [error, setError] = useState("");
  const [messages, setMessages] = useState([]);
  const [thinking, setThinking] = useState(false);


  useEffect(() => {
    if (!username) return;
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

          const savedDocument = sessionStorage.getItem("selectedDocument");

          const documentExists = documentData.some(
            (doc) => doc.document_id === savedDocument,
          );

          if (documentExists) {
            setSelectedDocument(savedDocument);
          }
        }
      } catch {
        if (!ignore) setError("Unable to load documents or chat history. Please refresh.");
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
  }, []);

  const handleDocumentSelect = (documentId) => {
    if (thinking || documentId === selectedDocument) {
      return;
    }

    setSelectedDocument(documentId);

    if (username && documentId) {
      sessionStorage.setItem("selectedDocument", documentId);
    } else {
      sessionStorage.removeItem("selectedDocument");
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
              {!username
                ? "Guest · Refresh clears PDFs and chats. Sign in before uploading to save them."
                : activeDocument
                ? "Searching selected document"
                : "Searching across all documents"}
            </p>
          </div>
          <div className="flex min-w-0 items-center gap-3">
            <ThemeToggle />
            <AccountMenu busy={thinking || uploading} />
          </div>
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
