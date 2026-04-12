import type { DocumentMeta, DocumentInsights, Source } from "../types";

const BASE = "/api";

async function parseJsonSafe(res: Response): Promise<unknown> {
  try {
    return await res.json();
  } catch {
    return null;
  }
}

async function ensureOk<T>(res: Response, fallbackMessage: string): Promise<T> {
  const body = await parseJsonSafe(res);
  if (!res.ok) {
    const maybeBody =
      body && typeof body === "object"
        ? (body as { detail?: unknown })
        : undefined;
    const detail =
      (maybeBody && typeof maybeBody.detail === "string" && maybeBody.detail) ||
      fallbackMessage;
    throw new Error(detail);
  }
  return body as T;
}

export const api = {
  async health(): Promise<{ ok: boolean; details: Record<string, unknown> }> {
    const res = await fetch(`${BASE}/health`);
    return ensureOk<{ ok: boolean; details: Record<string, unknown> }>(
      res,
      "Health check failed"
    );
  },

  async listDocuments(): Promise<{ documents: DocumentMeta[] }> {
    const res = await fetch(`${BASE}/documents`);
    return ensureOk<{ documents: DocumentMeta[] }>(res, "Failed to list documents");
  },

  async uploadDocument(file: File): Promise<DocumentMeta> {
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch(`${BASE}/documents/upload`, {
      method: "POST",
      body: formData,
    });
    return ensureOk<DocumentMeta>(res, "Upload failed");
  },

  async deleteDocument(docId: string): Promise<void> {
    const res = await fetch(`${BASE}/documents/${docId}`, { method: "DELETE" });
    await ensureOk(res, "Failed to delete document");
  },

  async chat(
    question: string,
    docIds?: string[]
  ): Promise<{ answer: string; sources: Source[] }> {
    const res = await fetch(`${BASE}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question, doc_ids: docIds }),
    });
    return ensureOk<{ answer: string; sources: Source[] }>(res, "Chat request failed");
  },

  async suggestions(docIds?: string[]): Promise<{ suggestions: string[] }> {
    const res = await fetch(`${BASE}/suggestions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ doc_ids: docIds }),
    });
    return ensureOk<{ suggestions: string[] }>(res, "Failed to load suggestions");
  },

  async insights(docId: string): Promise<DocumentInsights> {
    const res = await fetch(`${BASE}/documents/${docId}/insights`, {
      method: "POST",
    });
    return ensureOk<DocumentInsights>(res, "Failed to load document insights");
  },
};
