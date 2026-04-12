import ReactMarkdown from "react-markdown";
import { User, Bot, Copy, Check } from "lucide-react";
import clsx from "clsx";
import { useState } from "react";
import type { ChatMessage } from "../../types";
import { SourceCard } from "./SourceCard";

interface Props {
  message: ChatMessage;
  selectedSourceKey?: string | null;
  onSourceSelect?: (source: NonNullable<ChatMessage["sources"]>[number]) => void;
}

export function MessageBubble({ message, selectedSourceKey, onSourceSelect }: Props) {
  const isUser = message.role === "user";
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className={clsx("group flex gap-3", isUser ? "flex-row-reverse" : "flex-row")}>
      {/* Avatar */}
      <div
        className={clsx(
          "flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center mt-0.5",
          isUser
            ? "bg-slate-900 dark:bg-white/90"
            : "bg-gradient-to-br from-blue-600 to-indigo-600"
        )}
      >
        {isUser ? (
          <User size={14} className="text-white dark:text-slate-900" />
        ) : (
          <Bot size={14} className="text-white" />
        )}
      </div>

      {/* Content */}
      <div className={clsx("max-w-[75%] relative", isUser && "text-right")}>
        {/* Role label */}
        <div className={clsx("text-[11px] font-medium text-slate-400 dark:text-white/30 mb-1.5 px-1", isUser && "text-right")}>
          {isUser ? "You" : "DocuMind"}
        </div>

        <div
          className={clsx(
            "rounded-2xl px-4 py-3 text-[14px] leading-relaxed",
            isUser
              ? "bg-slate-900 dark:bg-white/90 text-white dark:text-slate-900 rounded-tr-md"
              : "bg-white dark:bg-white/[0.05] border border-slate-200 dark:border-white/[0.08] rounded-tl-md shadow-sm"
          )}
        >
          {isUser ? (
            <p>{message.content}</p>
          ) : (
            <div className="prose-chat text-slate-700 dark:text-white/70">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>

        {/* Actions for assistant messages */}
        {!isUser && (
          <div className="flex items-center gap-2 mt-1.5 px-1">
            <button
              onClick={handleCopy}
              className="flex items-center gap-1 text-[11px] text-slate-300 dark:text-white/20 hover:text-slate-500 dark:hover:text-white/40 transition-colors opacity-0 group-hover:opacity-100"
            >
              {copied ? <Check size={11} /> : <Copy size={11} />}
              {copied ? "Copied" : "Copy"}
            </button>
          </div>
        )}

        {/* Sources */}
        {!isUser && message.sources && message.sources.length > 0 && (
          <div className="mt-2">
            <SourceCard
              sources={message.sources}
              selectedSourceKey={selectedSourceKey}
              onSourceSelect={onSourceSelect}
            />
          </div>
        )}
      </div>
    </div>
  );
}
