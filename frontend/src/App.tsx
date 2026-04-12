import { useState, useCallback, useMemo } from "react";
import { useTheme } from "./hooks/useTheme";
import { useChat } from "./hooks/useChat";
import { useDocuments } from "./hooks/useDocuments";
import { Sidebar } from "./components/layout/Sidebar";
import { Header } from "./components/layout/Header";
import { ChatPanel } from "./components/chat/ChatPanel";
import { DocumentLibrary } from "./components/documents/DocumentLibrary";
import { LandingPage } from "./components/landing/LandingPage";

type View = "chat" | "documents";

export default function App() {
  const [showApp, setShowApp] = useState(false);
  const [view, setView] = useState<View>("chat");
  const [selectedDocIds, setSelectedDocIds] = useState<string[]>([]);

  const { dark, toggle: toggleTheme } = useTheme();
  const {
    documents,
    uploading,
    uploadFile,
    deleteDocument,
    deleteDocuments,
    fetchDocuments,
  } = useDocuments();
  const {
    sessions,
    currentSession,
    isLoading,
    sendMessage,
    startNewChat,
    restoreSession,
    deleteSession,
  } = useChat(selectedDocIds);

  const readyDocCount = useMemo(
    () => documents.filter((d) => d.status === "ready").length,
    [documents]
  );

  const toggleDoc = useCallback((docId: string) => {
    setSelectedDocIds((prev) =>
      prev.includes(docId) ? prev.filter((id) => id !== docId) : [...prev, docId]
    );
  }, []);

  const handleChatWithDoc = useCallback(
    (docId: string) => {
      setSelectedDocIds([docId]);
      startNewChat();
      setView("chat");
    },
    [startNewChat]
  );

  const handleChatWithDocs = useCallback(
    (docIds: string[]) => {
      if (docIds.length === 0) return;
      setSelectedDocIds(docIds);
      startNewChat();
      setView("chat");
    },
    [startNewChat]
  );

  const handleUpload = useCallback(
    async (file: File) => {
      await uploadFile(file);
      fetchDocuments();
    },
    [uploadFile, fetchDocuments]
  );

  if (!showApp) {
    return <LandingPage onLaunchApp={() => setShowApp(true)} />;
  }

  return (
    <div className="h-screen overflow-hidden flex bg-white dark:bg-[#0f1117]">
      <Sidebar
        view={view}
        onViewChange={setView}
        sessions={sessions}
        currentSessionId={currentSession?.id ?? null}
        onSelectSession={restoreSession}
        onDeleteSession={deleteSession}
        onNewChat={startNewChat}
        documents={documents}
        selectedDocIds={selectedDocIds}
        onToggleDoc={toggleDoc}
        dark={dark}
        onToggleTheme={toggleTheme}
      />
      <div className="flex-1 flex flex-col min-w-0">
        <Header
          view={view}
          documentsCount={documents.length}
          readyCount={readyDocCount}
        />
        <main className="flex-1 min-h-0 bg-slate-50 dark:bg-[#0b0d14]">
          {view === "chat" ? (
            <ChatPanel
              session={currentSession}
              isLoading={isLoading}
              documents={documents}
              selectedDocIds={selectedDocIds}
              onSend={sendMessage}
            />
          ) : (
            <DocumentLibrary
              documents={documents}
              uploading={uploading}
              onUpload={handleUpload}
              onDelete={deleteDocument}
              onDeleteMany={deleteDocuments}
              onChatWith={handleChatWithDoc}
              onChatWithMany={handleChatWithDocs}
            />
          )}
        </main>
      </div>
    </div>
  );
}
