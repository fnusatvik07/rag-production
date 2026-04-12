import { MessageSquare, X } from "lucide-react";
import clsx from "clsx";
import type { ChatSession } from "../../types";
import { formatRelativeTime } from "../../utils/formatters";

interface Props {
  sessions: ChatSession[];
  currentSessionId: string | null;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
}

export function ChatHistory({ sessions, currentSessionId, onSelect, onDelete }: Props) {
  if (sessions.length === 0) return null;

  return (
    <div className="space-y-1.5">
      <div className="px-3 py-2 text-[10px] font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-[0.16em]">
        Recent Chats
      </div>
      {sessions.map((session) => (
        <div
          key={session.id}
          onClick={() => onSelect(session.id)}
          className={clsx(
            "group flex items-center gap-2 px-3 py-2 rounded-xl cursor-pointer text-sm transition-all",
            session.id === currentSessionId
              ? "bg-primary-100 dark:bg-primary-950/50 text-primary-800 dark:text-primary-200"
              : "text-slate-600 dark:text-slate-300 hover:bg-slate-100/80 dark:hover:bg-slate-800/80"
          )}
        >
          <MessageSquare size={14} className="flex-shrink-0" />
          <span className="truncate flex-1">{session.title}</span>
          <span className="text-xs text-slate-500 dark:text-slate-400 flex-shrink-0 group-hover:hidden">
            {formatRelativeTime(session.updated_at)}
          </span>
          <button
            onClick={(e) => {
              e.stopPropagation();
              onDelete(session.id);
            }}
            className="hidden group-hover:block flex-shrink-0 p-0.5 rounded hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-400"
          >
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}
