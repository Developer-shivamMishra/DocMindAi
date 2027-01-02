import {FileText,Files,BookOpen}  from "lucide-react"
import FileUpload from './FileUpload'

const Sidebar = ({documents,selectedDocument,onSelect,onUpload,uploading})=>{




    return(
         <aside className="w-72 shrink-0 h-screen bg-surface border-r border-line flex flex-col">

            {/* Logo */}

            <div className="flex items-center gap-3 p-5">

                <div className="bg-indigo-600 text-white p-2 rounded-xl">
                    <BookOpen size={24} />
                </div>

                <h1 className="text-xl font-bold text-ink">
                    DocMind AI
                </h1>

            </div>

            {/* Upload section */}

            <div className="px-5 py-3">

                <FileUpload
                    onUpload={onUpload}
                    uploading={uploading}
                />

            </div>

            {/* Documents section */}

            <div className="flex-1 overflow-y-auto p-5">

                <p className="mb-4 text-xs font-semibold uppercase tracking-wider text-muted">
                    Documents ({documents.length})
                </p>

                {/* All documents */}

                <button
                    onClick={() => onSelect(null)}
                    className={`flex w-full items-center gap-3 rounded-lg
                    p-3 text-sm cursor-pointer transition-colors
                    ${
                        selectedDocument === null
                            ? "bg-tint text-accent"
                            : "text-secondary hover:bg-hover"
                    }`}
                >
                    <Files size={18} />

                    All documents

                </button>

                {/* Individual documents */}

                {documents.map((doc) => (

                    <button
                        key={doc.document_id}

                        onClick={() => onSelect(doc.document_id)}

                        className={`mt-2 flex w-full items-center gap-3
                        rounded-lg p-3 text-left cursor-pointer
                        transition-colors
                        ${
                            selectedDocument === doc.document_id
                                ? "bg-tint text-accent"
                                : "text-secondary hover:bg-hover"
                        }`}
                    >

                        <FileText
                            size={20}
                            className="shrink-0"
                        />

                        <div className="min-w-0">

                            <p className="truncate text-sm font-medium">
                                {doc.filename}
                            </p>

                            <p className="mt-1 text-xs text-muted">
                                {doc.pages} pages · {doc.chunks} chunks
                            </p>

                        </div>

                    </button>

                ))}

                {/* Empty state */}

                {documents.length === 0 && (

                    <p className="mt-6 text-center text-sm text-muted">
                        No documents uploaded yet.
                    </p>

                )}

            </div>

        </aside>
    );
};

export default Sidebar;
