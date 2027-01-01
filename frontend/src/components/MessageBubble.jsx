import ReactMarkdown from "react-markdown";
import { Bot, FileText, User } from "lucide-react";

const MessageBubble = ({ message }) => {
  const isUser = message.role === "user";

  return (
    <div
      className={`flex items-start gap-3 ${
        isUser ? "flex-row-reverse" : "flex-row"
      }`}
    >
      {/* Avatar */}

      <div
        className={`flex h-9 w-9 shrink-0 items-center
                justify-center rounded-full ${
                  isUser
                    ? "bg-indigo-600 text-white"
                    : "bg-indigo-100 text-indigo-600"
                }`}
      >
        {isUser ? <User size={18} /> : <Bot size={18} />}
      </div>

      {/* Message content */}

      <div className="max-w-[80%] min-w-0">
        <p
          className={`mb-1 text-xs font-medium text-slate-500 ${
            isUser ? "text-right" : "text-left"
          }`}
        >
          {isUser ? "You" : "DocMind AI"}
        </p>

        <div
          className={`rounded-2xl px-5 py-3 text-sm
                    leading-7 break-words ${
                      isUser
                        ? "bg-indigo-600 text-white rounded-tr-sm"
                        : "bg-white text-slate-800 border border-slate-200 rounded-tl-sm"
                    }`}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <ReactMarkdown
              skipHtml
              components={{
                p: ({ children }) => (
                  <p className="mb-2 last:mb-0">{children}</p>
                ),

                strong: ({ children }) => (
                  <strong className="font-semibold">{children}</strong>
                ),

                ul: ({ children }) => (
                  <ul className="my-2 list-disc pl-5">{children}</ul>
                ),

                ol: ({ children }) => (
                  <ol className="my-2 list-decimal pl-5">{children}</ol>
                ),

                li: ({ children }) => <li className="mb-1">{children}</li>,

                img: () => null,

                a: ({ children }) => <span>{children}</span>,
              }}
            >
              {message.content}
            </ReactMarkdown>
          )}
        </div>

        {/* Source citations */}

        {!isUser && message.sources?.length > 0 && (
          <div className="mt-3">
            <p className="mb-2 text-xs font-medium text-slate-400">Sources</p>

            <div className="flex flex-wrap gap-2">
              {message.sources.map((source, index) => (
                <div
                  key={`${source.source}-${source.page_number}-${index}`}
                  className="flex max-w-full items-center gap-2
                                    rounded-lg border border-slate-200
                                    bg-white px-3 py-2 text-xs text-slate-600"
                >
                  <FileText size={14} className="shrink-0 text-indigo-500" />

                  <span className="truncate">{source.source}</span>

                  <span className="shrink-0 text-slate-400">
                    Page {source.page_number}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default MessageBubble;
