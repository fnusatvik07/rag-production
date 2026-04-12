import { useState, useEffect, useCallback } from "react";
import { api } from "../api/client";
import type { DocumentMeta } from "../types";

export function useDocuments() {
  const [documents, setDocuments] = useState<DocumentMeta[]>([]);
  const [uploading, setUploading] = useState(false);

  const fetchDocuments = useCallback(async () => {
    try {
      const data = await api.listDocuments();
      setDocuments(data.documents);
    } catch {
      // silently fail
    }
  }, []);

  const uploadFile = useCallback(
    async (file: File) => {
      setUploading(true);
      try {
        await api.uploadDocument(file);
        await fetchDocuments();
      } finally {
        setUploading(false);
      }
    },
    [fetchDocuments]
  );

  const deleteDocument = useCallback(
    async (docId: string) => {
      await api.deleteDocument(docId);
      await fetchDocuments();
    },
    [fetchDocuments]
  );

  const deleteDocuments = useCallback(
    async (docIds: string[]) => {
      await Promise.all(docIds.map((id) => api.deleteDocument(id)));
      await fetchDocuments();
    },
    [fetchDocuments]
  );

  useEffect(() => {
    fetchDocuments();
  }, [fetchDocuments]);

  return {
    documents,
    uploading,
    uploadFile,
    deleteDocument,
    deleteDocuments,
    fetchDocuments,
  };
}
