import { useEffect, useMemo, useRef, useState } from "react";
import { MessageSquare, Bot, Download } from "lucide-react";
import type { ChatSession, DocumentMeta, Source } from "../../types";
import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";
import { SmartSuggestions } from "./SmartSuggestions";
import { EmptyState } from "../common/EmptyState";
import { LoadingSpinner } from "../common/LoadingSpinner";
import { PdfPreviewPane } from "./PdfPreviewPane";

interface Props {
  session: ChatSession | null;
  isLoading: boolean;
  documents: DocumentMeta[];
  selectedDocIds: string[];
  onSend: (message: string) => void;
}

function sanitizeFileName(input: string): string {
  return input.replace(/[^a-z0-9-_]+/gi, "-").replace(/-+/g, "-").toLowerCase();
}

function downloadFile(content: string, fileName: string, mimeType: string) {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function getSourceKey(source: Source): string {
  return `${source.doc_id}:${source.page}:${source.chunk_index}`;
}

export function ChatPanel({ session, isLoading, documents, selectedDocIds, onSend }: Props) {
  const layoutRef = useRef<HTMLDivElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const [activeSource, setActiveSource] = useState<Source | null>(null);
  const [pdfPaneWidth, setPdfPaneWidth] = useState(46);
  const [isResizing, setIsResizing] = useState(false);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [session?.messages.length, isLoading]);

  const messages = session?.messages ?? [];
  const activeSourceKey = activeSource ? getSourceKey(activeSource) : null;
  const latestAssistantSources = useMemo(() => {
    const latest = [...messages]
      .reverse()
      .find((msg) => msg.role === "assistant" && msg.sources && msg.sources.length > 0);
    return latest?.sources ?? [];
  }, [messages]);

  useEffect(() => {
    const assistantWithSources = [...messages]
      .reverse()
      .find((msg) => msg.role === "assistant" && msg.sources && msg.sources.length > 0);

    if (!assistantWithSources || !assistantWithSources.sources?.[0]) {
      setActiveSource(null);
      return;
    }

    const firstSource = assistantWithSources.sources[0];
    const sourceStillVisible = messages.some(
      (msg) =>
        msg.role === "assistant" &&
        msg.sources?.some((source) => getSourceKey(source) === activeSourceKey)
    );

    if (!sourceStillVisible || !activeSourceKey) {
      setActiveSource(firstSource);
    }
  }, [messages, activeSourceKey]);

  useEffect(() => {
    if (!isResizing) return;

    const onMove = (event: MouseEvent) => {
      const rect = layoutRef.current?.getBoundingClientRect();
      if (!rect) return;
      const rightWidth = ((rect.right - event.clientX) / rect.width) * 100;
      setPdfPaneWidth(Math.min(70, Math.max(30, rightWidth)));
    };

    const onUp = () => {
      setIsResizing(false);
      document.body.style.cursor = "";
      document.body.style.userSelect = "";
    };

    document.body.style.cursor = "col-resize";
    document.body.style.userSelect = "none";
    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);

    return () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
      document.body.style.cursor = "";
      document.body.style.userSelect = "";
    };
  }, [isResizing]);

  const canExport = !!session && session.messages.length > 0;

  const exportMarkdown = () => {
    if (!session) return;
    const lines = [`# ${session.title}`, "", `Exported: ${new Date().toISOString()}`, "", "---", ""];
    session.messages.forEach((msg) => {
      lines.push(`## ${msg.role === "user" ? "User" : "Assistant"}`, "", msg.content, "");
      if (msg.sources && msg.sources.length > 0) {
        lines.push("### Sources");
        msg.sources.forEach((s) => lines.push(`- ${s.source} (Page ${s.page}, ${(s.score * 100).toFixed(0)}% match)`));
        lines.push("");
      }
      lines.push("---", "");
    });
    downloadFile(lines.join("\n"), `${sanitizeFileName(session.title || "chat")}.md`, "text/markdown;charset=utf-8");
  };

  return (
    <div ref={layoutRef} className="flex h-full min-h-0">
      <div className="flex flex-col flex-1 min-w-0">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto scrollbar-thin px-4 sm:px-6 py-6">
          <div className="max-w-3xl mx-auto space-y-6">
            {messages.length === 0 ? (
              <div className="flex flex-col items-center justify-center min-h-[60vh]">
                <EmptyState
                  icon={<Bot size={36} />}
                  title="Start a conversation"
                  description="Upload documents then ask questions. Every answer is grounded in your data with source citations."
                >
                  <SmartSuggestions
                    key={selectedDocIds.join(",") || "all-docs"}
                    docIds={selectedDocIds}
                    onSelect={onSend}
                  />
                </EmptyState>
              </div>
            ) : (
              <>
                {messages.map((msg) => (
                  <MessageBubble
                    key={msg.id}
                    message={msg}
                    selectedSourceKey={activeSourceKey}
                    onSourceSelect={setActiveSource}
                  />
                ))}
                {isLoading && (
                  <div className="flex gap-3">
                    <div className="w-8 h-8 rounded-full bg-gradient-to-br from-blue-600 to-indigo-600 flex items-center justify-center">
                      <Bot size={14} className="text-white" />
                    </div>
                    <div>
                      <div className="text-[11px] font-medium text-slate-400 dark:text-white/30 mb-1.5 px-1">DocuMind</div>
                      <div className="rounded-2xl rounded-tl-md bg-white dark:bg-white/[0.05] border border-slate-200 dark:border-white/[0.08] px-4 py-3 shadow-sm">
                        <div className="flex items-center gap-2">
                          <LoadingSpinner className="w-4 h-4" />
                          <span className="text-xs text-slate-400 dark:text-white/30">Thinking...</span>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </>
            )}
            <div ref={bottomRef} />
          </div>
        </div>

        {/* Footer bar */}
        {(selectedDocIds.length > 0 || canExport) && (
          <div className="mx-4 sm:mx-6 mb-1.5 flex items-center justify-between gap-2">
            {selectedDocIds.length > 0 ? (
              <div className="flex items-center gap-1.5 text-[11px] text-blue-600 dark:text-blue-400 font-medium">
                <MessageSquare size={11} />
                Scoped to {selectedDocIds.length} doc{selectedDocIds.length > 1 ? "s" : ""}
              </div>
            ) : <div />}
            {canExport && (
              <button
                onClick={exportMarkdown}
                className="inline-flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] text-slate-400 dark:text-white/20 hover:text-slate-600 dark:hover:text-white/50 hover:bg-slate-100 dark:hover:bg-white/[0.04] transition-colors"
              >
                <Download size={10} />
                Export
              </button>
            )}
          </div>
        )}

        <ChatInput onSend={onSend} disabled={isLoading} />
      </div>

      {/* Resize handle */}
      <div
        className="hidden md:flex w-1.5 cursor-col-resize items-center justify-center hover:bg-blue-100 dark:hover:bg-blue-500/10 transition-colors rounded-full"
        onMouseDown={() => setIsResizing(true)}
        role="separator"
        aria-label="Resize PDF panel"
      >
        <div className="w-px h-8 bg-slate-200 dark:bg-white/10 rounded-full" />
      </div>

      <PdfPreviewPane
        source={activeSource}
        sources={latestAssistantSources}
        documents={documents}
        widthPercent={pdfPaneWidth}
        onToggleExpand={() => setPdfPaneWidth((p) => (p < 60 ? 66 : 46))}
        onSourceChange={setActiveSource}
      />
    </div>
  );
}
