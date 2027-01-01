import { useState } from "react";
import { ArrowUp, LoaderCircle } from "lucide-react";

const ChatInput = ({ onSend, thinking, disabled }) => {
  const [question, setQuestion] = useState("");
  const trimedQuestion = question.trim();

  const isvalid = trimedQuestion.length >= 3 && trimedQuestion.length <= 1000;

  const canSend = isvalid && !thinking && !disabled;

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!canSend) return;

    const success = await onSend(trimedQuestion);

    if (success) {
      setQuestion("");
    }
  };

  const handleKeyDown = (event) => {
    if (
      event.key === "Enter" &&
      !event.shiftKey &&
      !event.nativeEvent.isComposing
    ) {
      event.preventDefault();
      if (!event.repeat && canSend) {
        event.currentTarget.form.requestSubmit();
      }
    }
  };

  return (
    <div className="w-full px-6 pb-6 pt-3">
      <form onSubmit={handleSubmit} className="mx-auto max-w-3xl">
        <div
          className="rounded-2xl border border-slate-200
                    bg-white p-4 shadow-sm transition-colors
                    focus-within:border-indigo-400"
        >
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            onKeyDown={handleKeyDown}
            placeholder={
              disabled
                ? "Upload a document to get started..."
                : "Ask anything about your documents..."
            }
            disabled={thinking || disabled}
            maxLength={1000}
            rows={2}
            aria-label="Ask a question"
            className="w-full resize-none bg-transparent
                        text-sm text-slate-800 outline-none
                        placeholder:text-slate-400
                        disabled:cursor-not-allowed"
          />

          <div className="mt-3 flex items-center justify-between">
            <span className="text-xs text-slate-400">
              {question.length}/1000
            </span>

            <button
              type="submit"
              disabled={!canSend}
              aria-label="Send question"
              className="flex h-10 w-10 items-center
                            justify-center rounded-xl bg-indigo-600
                            text-white transition-colors
                            hover:bg-indigo-700
                            disabled:cursor-not-allowed
                            disabled:opacity-40"
            >
              {thinking ? (
                <LoaderCircle size={20} className="animate-spin" />
              ) : (
                <ArrowUp size={20} />
              )}
            </button>
          </div>
        </div>

        <p className="mt-2 text-center text-xs text-slate-400">
          AI can make mistakes. Verify answers with the cited sources.
        </p>
      </form>
    </div>
  );
};

export default ChatInput;
