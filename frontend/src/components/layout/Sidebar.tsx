import {
  Brain,
  Plus,
  MessageSquare,
  FolderOpen,
  FileText,
  X,
} from "lucide-react";
import clsx from "clsx";
import type { ChatSession, DocumentMeta } from "../../types";
import { ChatHistory } from "../chat/ChatHistory";
import { ThemeToggle } from "../common/ThemeToggle";

interface Props {
  view: "chat" | "documents";
  onViewChange: (view: "chat" | "documents") => void;
  sessions: ChatSession[];
  currentSessionId: string | null;
  onSelectSession: (id: string) => void;
  onDeleteSession: (id: string) => void;
  onNewChat: () => void;
  documents: DocumentMeta[];
  selectedDocIds: string[];
  onToggleDoc: (docId: string) => void;
  dark: boolean;
  onToggleTheme: () => void;
}

export function Sidebar({
  view,
  onViewChange,
  sessions,
  currentSessionId,
  onSelectSession,
  onDeleteSession,
  onNewChat,
  documents,
  selectedDocIds,
  onToggleDoc,
  dark,
  onToggleTheme,
}: Props) {
  const readyDocs = documents.filter((d) => d.status === "ready");

  return (
    <aside className="w-[64px] md:w-64 h-full flex flex-col border-r border-slate-200 dark:border-white/[0.06] bg-white dark:bg-[#0f1117]">
      {/* Brand */}
      <div className="px-4 py-4 flex items-center md:gap-2.5 justify-center md:justify-start border-b border-slate-100 dark:border-white/[0.04]">
        <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center flex-shrink-0">
          <Brain size={15} className="text-white" />
        </div>
        <span className="hidden md:block text-sm font-bold text-slate-900 dark:text-white tracking-tight">
          DocuMind
        </span>
      </div>

      {/* Nav */}
      <div className="px-2 py-3 space-y-0.5">
        <button
          onClick={() => onViewChange("chat")}
          className={clsx(
            "w-full flex items-center justify-center md:justify-start gap-2 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors",
            view === "chat"
              ? "bg-blue-50 dark:bg-blue-500/10 text-blue-700 dark:text-blue-400"
              : "text-slate-500 dark:text-white/40 hover:bg-slate-50 dark:hover:bg-white/[0.03]"
          )}
        >
          <MessageSquare size={15} />
          <span className="hidden md:inline">Chat</span>
        </button>
        <button
          onClick={() => onViewChange("documents")}
          className={clsx(
            "w-full flex items-center justify-center md:justify-start gap-2 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors",
            view === "documents"
              ? "bg-blue-50 dark:bg-blue-500/10 text-blue-700 dark:text-blue-400"
              : "text-slate-500 dark:text-white/40 hover:bg-slate-50 dark:hover:bg-white/[0.03]"
          )}
        >
          <FolderOpen size={15} />
          <span className="hidden md:inline">Documents</span>
          {readyDocs.length > 0 && (
            <span className="hidden md:inline ml-auto text-[11px] text-slate-400 dark:text-white/25">{readyDocs.length}</span>
          )}
        </button>
      </div>

      {/* New Chat */}
      {view === "chat" && (
        <div className="px-2 pb-2">
          <button
            onClick={onNewChat}
            className="w-full flex items-center justify-center md:justify-start gap-2 px-3 py-2 rounded-lg text-[13px] font-medium border border-dashed border-slate-200 dark:border-white/10 text-slate-500 dark:text-white/30 hover:text-blue-600 dark:hover:text-blue-400 hover:border-blue-300 dark:hover:border-blue-500/30 hover:bg-blue-50 dark:hover:bg-blue-500/5 transition-colors"
          >
            <Plus size={15} />
            <span className="hidden md:inline">New Chat</span>
          </button>
        </div>
      )}

      {/* Scope */}
      {view === "chat" && readyDocs.length > 0 && (
        <div className="hidden md:block px-3 pt-3 pb-1 border-t border-slate-100 dark:border-white/[0.04]">
          <div className="text-[10px] font-medium uppercase tracking-wider text-slate-400 dark:text-white/20 mb-2 px-1">
            Scope
          </div>
          <div className="space-y-px max-h-28 overflow-y-auto scrollbar-thin">
            {readyDocs.map((doc) => {
              const isSelected = selectedDocIds.includes(doc.doc_id);
              return (
                <button
                  key={doc.doc_id}
                  onClick={() => onToggleDoc(doc.doc_id)}
                  className={clsx(
                    "w-full flex items-center gap-2 px-2 py-1.5 rounded-lg text-[12px] transition-colors",
                    isSelected
                      ? "bg-blue-50 dark:bg-blue-500/10 text-blue-700 dark:text-blue-400"
                      : "text-slate-500 dark:text-white/30 hover:bg-slate-50 dark:hover:bg-white/[0.03]"
                  )}
                >
                  <FileText size={11} className="flex-shrink-0" />
                  <span className="truncate flex-1 text-left">{doc.original_name}</span>
                  {isSelected && <X size={11} className="flex-shrink-0 opacity-50" />}
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Chat History */}
      {view === "chat" ? (
        <div className="hidden md:block flex-1 min-h-0 overflow-y-auto scrollbar-thin px-2 pt-3 border-t border-slate-100 dark:border-white/[0.04]">
          <ChatHistory
            sessions={sessions}
            currentSessionId={currentSessionId}
            onSelect={onSelectSession}
            onDelete={onDeleteSession}
          />
        </div>
      ) : (
        <div className="flex-1" />
      )}

      {/* Theme */}
      <div className="px-3 py-3 border-t border-slate-100 dark:border-white/[0.04]">
        <div className="flex items-center justify-center md:justify-between">
          <span className="hidden md:block text-[11px] text-slate-400 dark:text-white/20">
            {dark ? "Dark" : "Light"}
          </span>
          <ThemeToggle dark={dark} toggle={onToggleTheme} />
        </div>
      </div>
    </aside>
  );
}
