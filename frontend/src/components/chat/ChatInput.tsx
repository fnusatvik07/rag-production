import { useState, useRef } from "react";
import { ArrowUp } from "lucide-react";

interface Props {
  onSend: (message: string) => void;
  disabled: boolean;
}

export function ChatInput({ onSend, disabled }: Props) {
  const [text, setText] = useState("");
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const handleSend = () => {
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSend(trimmed);
    setText("");
    inputRef.current?.focus();
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="px-4 pb-4 sm:px-6 sm:pb-5 pt-2">
      <div className="max-w-3xl mx-auto">
        <div className="flex items-end gap-2 p-1.5 rounded-2xl border border-slate-200 dark:border-white/[0.08] bg-white dark:bg-white/[0.03] focus-within:border-blue-400 dark:focus-within:border-blue-500/50 focus-within:shadow-lg focus-within:shadow-blue-500/[0.06] transition-all">
          <textarea
            ref={inputRef}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about your documents..."
            rows={1}
            className="flex-1 resize-none bg-transparent px-3 py-2.5 text-[14px] focus:outline-none placeholder:text-slate-300 dark:placeholder:text-white/20 text-slate-900 dark:text-white"
            style={{ maxHeight: "120px" }}
            onInput={(e) => {
              const el = e.currentTarget;
              el.style.height = "auto";
              el.style.height = Math.min(el.scrollHeight, 120) + "px";
            }}
          />
          <button
            onClick={handleSend}
            disabled={!text.trim() || disabled}
            className="w-9 h-9 flex items-center justify-center rounded-xl bg-slate-900 dark:bg-white/90 text-white dark:text-slate-900 disabled:opacity-20 disabled:cursor-not-allowed hover:bg-slate-700 dark:hover:bg-white transition-all flex-shrink-0"
          >
            <ArrowUp size={16} />
          </button>
        </div>
        <p className="text-center text-[10px] text-slate-300 dark:text-white/15 mt-2">
          Responses are grounded in your uploaded documents with source citations
        </p>
      </div>
    </div>
  );
}
