import { useState, useCallback } from "react";
import { api } from "../api/client";
import type { ChatMessage, ChatSession } from "../types";
import { loadFromStorage, saveToStorage } from "../utils/storage";

const STORAGE_KEY = "documind_sessions";
const MAX_SESSIONS = 50;

function generateId(): string {
  return Math.random().toString(36).slice(2, 10);
}

export function useChat(selectedDocIds: string[]) {
  const [sessions, setSessions] = useState<ChatSession[]>(
    () => loadFromStorage<ChatSession[]>(STORAGE_KEY) ?? []
  );
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const currentSession = sessions.find((s) => s.id === currentSessionId) ?? null;

  const persist = useCallback((updated: ChatSession[]) => {
    const trimmed = updated.slice(0, MAX_SESSIONS);
    setSessions(trimmed);
    saveToStorage(STORAGE_KEY, trimmed);
  }, []);

  const startNewChat = useCallback(() => {
    setCurrentSessionId(null);
  }, []);

  const restoreSession = useCallback((id: string) => {
    setCurrentSessionId(id);
  }, []);

  const deleteSession = useCallback(
    (id: string) => {
      const updated = sessions.filter((s) => s.id !== id);
      persist(updated);
      if (currentSessionId === id) setCurrentSessionId(null);
    },
    [sessions, currentSessionId, persist]
  );

  const sendMessage = useCallback(
    async (question: string) => {
      setIsLoading(true);

      const userMsg: ChatMessage = {
        id: generateId(),
        role: "user",
        content: question,
        timestamp: Date.now(),
      };

      let session: ChatSession;
      let updatedSessions: ChatSession[];

      if (currentSessionId) {
        updatedSessions = sessions.map((s) =>
          s.id === currentSessionId
            ? {
                ...s,
                messages: [...s.messages, userMsg],
                updated_at: Date.now(),
              }
            : s
        );
        session = updatedSessions.find((s) => s.id === currentSessionId)!;
      } else {
        session = {
          id: generateId(),
          title: question.slice(0, 50),
          messages: [userMsg],
          created_at: Date.now(),
          updated_at: Date.now(),
        };
        updatedSessions = [session, ...sessions];
        setCurrentSessionId(session.id);
      }

      persist(updatedSessions);

      try {
        const docIds = selectedDocIds.length > 0 ? selectedDocIds : undefined;
        const result = await api.chat(question, docIds);

        const assistantMsg: ChatMessage = {
          id: generateId(),
          role: "assistant",
          content: result.answer,
          sources: result.sources,
          timestamp: Date.now(),
        };

        const final = updatedSessions.map((s) =>
          s.id === session.id
            ? {
                ...s,
                messages: [...s.messages, assistantMsg],
                updated_at: Date.now(),
              }
            : s
        );
        persist(final);
      } catch {
        const errMsg: ChatMessage = {
          id: generateId(),
          role: "assistant",
          content: "Sorry, something went wrong. Please try again.",
          timestamp: Date.now(),
        };
        const final = updatedSessions.map((s) =>
          s.id === session.id
            ? {
                ...s,
                messages: [...s.messages, errMsg],
                updated_at: Date.now(),
              }
            : s
        );
        persist(final);
      } finally {
        setIsLoading(false);
      }
    },
    [sessions, currentSessionId, selectedDocIds, persist]
  );

  return {
    sessions,
    currentSession,
    isLoading,
    sendMessage,
    startNewChat,
    restoreSession,
    deleteSession,
  };
}
