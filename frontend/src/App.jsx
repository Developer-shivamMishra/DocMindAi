import { useEffect, useState } from "react";
import { getDocuments, uploadDocument } from "./services/api";
import { LoaderCircle, MessageSquareText } from "lucide-react";
import Sidebar from "./components/Sidebar";

const App = () => {
  const [documents, setDocuments] = useState([]);

  const [selectedDocument, setSelectedDocument] = useState(null);

  const [uploading, setUploading] = useState(false);

  const [loading, setLoading] = useState(true);

  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;

    const loadDocuments = async () => {
      try {
        const data = await getDocuments();

        if (!ignore) {
          setDocuments(data);
        }
      } catch (error) {
        if (!ignore) {
          setError("Unable to load documents");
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
  }, []);

  const handleUpload = async (file) => {
    try {
      setUploading(true);
      setError("");

      const result = await uploadDocument(file);
      const uploadDocuments = await getDocuments();

      setDocuments(uploadDocuments);
      setSelectedDocument(result.document_id);
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        typeof detail === "string" ? detail : "Unable to upload document.",
      );
    } finally {
      setUploading(false);
    }
  };

  const activeDocument = documents.find(
    (doc) => doc.document_id === selectedDocument,
  );

  if (loading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <LoaderCircle size={32} className="animate-spin text-indigo-600" />
      </div>
    );
  }

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      <Sidebar
        documents={documents}
        selectedDocument={selectedDocument}
        onSelect={setSelectedDocument}
        onUpload={handleUpload}
        uploading={uploading}
      />

      <main className="flex flex-1 flex-col min-w-0">
        {/* Header */}

        <header className="border-b border-slate-200 bg-white px-6 py-5">
          <h2 className="truncate font-semibold text-slate-800">
            {activeDocument?.filename || "All documents"}
          </h2>

          <p className="mt-1 text-xs text-slate-400">
            {activeDocument
              ? "Searching selected document"
              : "Searching across all documents"}
          </p>
        </header>

        {/* Error message */}

        {error && (
          <div
            role="alert"
            className="mx-6 mt-4 rounded-lg bg-red-50 p-4 text-sm text-red-600"
          >
            {error}
          </div>
        )}

        {/* Chat placeholder */}

        <div className="flex flex-1 flex-col items-center justify-center px-6">
          <div className="mb-5 rounded-2xl bg-indigo-100 p-4">
            <MessageSquareText size={36} className="text-indigo-600" />
          </div>

          <h2 className="text-3xl font-semibold text-slate-800">
            Chat with your documents
          </h2>

          <p className="mt-3 text-center text-slate-500">
            {documents.length === 0
              ? "Upload a PDF to get started."
              : "Select a document and ask a question."}
          </p>
        </div>
      </main>
    </div>
  );
};

export default App;
