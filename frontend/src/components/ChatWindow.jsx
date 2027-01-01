import { MessageSquareText,Bot } from "lucide-react";
import { useEffect, useRef } from "react";
import MessageBubble from "./MessageBubble";
import ChatInput from "./ChatInput";

const ChatWindow = ({ messages, onSend, thinking, disabled }) => {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, thinking]);

  return (
    <div className="flex flex-1 flex-col min-h-0">
      {/* Messages container */}

      <div className="flex-1 overflow-y-auto px-6 py-6">
        {/* Empty state */}

        {messages.length === 0 && !thinking && (
          <div className="flex h-full flex-col items-center justify-center">
            <div className="mb-5 rounded-2xl bg-indigo-100 p-4">
              <MessageSquareText size={36} className="text-indigo-600" />
            </div>

            <h2 className="text-3xl font-semibold text-slate-800">
              Chat with your documents
            </h2>

            <p className="mt-3 text-center text-sm text-slate-500">
              {disabled
                ? "Upload a PDF to get started."
                : "Ask a question about your documents."}
            </p>
          </div>
        )}

        {/* Conversation */}

        <div className="mx-auto max-w-3xl space-y-6">
          {messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))}

          {/* AI loading indicator */}

          {thinking && (
            <div
              role="status"
              aria-label="Generating answer"
              className="flex items-center gap-3"
            >
              <div
                className="flex h-9 w-9 shrink-0
                                items-center justify-center rounded-full
                                bg-indigo-100 text-indigo-600"
              >
                <Bot size={18} />
              </div>

              <div
                className="flex items-center gap-1.5
                                rounded-2xl rounded-tl-sm border
                                border-slate-200 bg-white px-5 py-4"
              >
                <span
                  className="h-2 w-2 animate-bounce
                                    rounded-full bg-indigo-400"
                />

                <span
                  className="h-2 w-2 animate-bounce
                                    rounded-full bg-indigo-400"
                  style={{ animationDelay: "150ms" }}
                />

                <span
                  className="h-2 w-2 animate-bounce
                                    rounded-full bg-indigo-400"
                  style={{ animationDelay: "300ms" }}
                />
              </div>
            </div>
          )}

          {/* Scroll target */}

          <div ref={bottomRef} />
        </div>
      </div>

      {/* Question input */}

      <ChatInput onSend={onSend} thinking={thinking} disabled={disabled} />
    </div>
  );
};

export default ChatWindow;
