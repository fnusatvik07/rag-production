import { useMemo, useState } from "react";
import { FolderOpen, Search, ArrowUpDown, Filter, Tag, Star } from "lucide-react";
import type { DocumentMeta } from "../../types";
import { UploadDropzone } from "./UploadDropzone";
import { DocumentCard } from "./DocumentCard";
import { EmptyState } from "../common/EmptyState";
import { loadFromStorage, saveToStorage } from "../../utils/storage";

type StatusFilter = "all" | "ready" | "ingesting" | "error";
type SortBy = "newest" | "oldest" | "name" | "chunks";

interface DocPreference {
  pinned: boolean;
  tags: string[];
}

type PreferenceMap = Record<string, DocPreference>;

const PREFS_KEY = "documind_doc_preferences";

interface Props {
  documents: DocumentMeta[];
  uploading: boolean;
  onUpload: (file: File) => void;
  onDelete: (id: string) => void;
  onDeleteMany: (ids: string[]) => Promise<void>;
  onChatWith: (docId: string) => void;
  onChatWithMany: (docIds: string[]) => void;
}

function normalizeTag(tag: string): string {
  return tag.trim().replace(/\s+/g, " ").toLowerCase();
}

export function DocumentLibrary({
  documents,
  uploading,
  onUpload,
  onDelete,
  onDeleteMany,
  onChatWith,
  onChatWithMany,
}: Props) {
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<StatusFilter>("all");
  const [sortBy, setSortBy] = useState<SortBy>("newest");
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [bulkTag, setBulkTag] = useState("");
  const [prefs, setPrefs] = useState<PreferenceMap>(
    () => loadFromStorage<PreferenceMap>(PREFS_KEY) ?? {}
  );

  const updatePrefs = (updater: (prev: PreferenceMap) => PreferenceMap) => {
    setPrefs((prev) => {
      const next = updater(prev);
      saveToStorage(PREFS_KEY, next);
      return next;
    });
  };

  const togglePin = (id: string) => {
    updatePrefs((prev) => {
      const current = prev[id] ?? { pinned: false, tags: [] };
      return {
        ...prev,
        [id]: { ...current, pinned: !current.pinned },
      };
    });
  };

  const addTag = (id: string, rawTag: string) => {
    const tag = normalizeTag(rawTag);
    if (!tag) return;
    updatePrefs((prev) => {
      const current = prev[id] ?? { pinned: false, tags: [] };
      if (current.tags.includes(tag)) return prev;
      return {
        ...prev,
        [id]: { ...current, tags: [...current.tags, tag] },
      };
    });
  };

  const removeTag = (id: string, rawTag: string) => {
    const tag = normalizeTag(rawTag);
    updatePrefs((prev) => {
      const current = prev[id] ?? { pinned: false, tags: [] };
      return {
        ...prev,
        [id]: { ...current, tags: current.tags.filter((t) => t !== tag) },
      };
    });
  };

  const stats = useMemo(() => {
    const ready = documents.filter((d) => d.status === "ready").length;
    const ingesting = documents.filter((d) => d.status === "ingesting").length;
    const pages = documents.reduce((sum, d) => sum + d.page_count, 0);
    const chunks = documents.reduce((sum, d) => sum + d.chunk_count, 0);
    const pinned = documents.filter((d) => prefs[d.id]?.pinned).length;
    return { ready, ingesting, pages, chunks, pinned };
  }, [documents, prefs]);

  const visibleDocuments = useMemo(() => {
    const normalizedQuery = query.trim().toLowerCase();

    const filtered = documents.filter((doc) => {
      const docTags = prefs[doc.id]?.tags ?? [];
      const matchesQuery =
        normalizedQuery.length === 0 ||
        doc.original_name.toLowerCase().includes(normalizedQuery) ||
        docTags.some((tag) => tag.includes(normalizedQuery));
      const matchesStatus = statusFilter === "all" || doc.status === statusFilter;
      return matchesQuery && matchesStatus;
    });

    return filtered.sort((a, b) => {
      const aPinned = prefs[a.id]?.pinned ? 1 : 0;
      const bPinned = prefs[b.id]?.pinned ? 1 : 0;
      if (aPinned !== bPinned) return bPinned - aPinned;

      if (sortBy === "newest") {
        return new Date(b.upload_time).getTime() - new Date(a.upload_time).getTime();
      }
      if (sortBy === "oldest") {
        return new Date(a.upload_time).getTime() - new Date(b.upload_time).getTime();
      }
      if (sortBy === "name") {
        return a.original_name.localeCompare(b.original_name);
      }
      return b.chunk_count - a.chunk_count;
    });
  }, [documents, query, statusFilter, sortBy, prefs]);

  const selectedDocs = useMemo(
    () => documents.filter((doc) => selectedIds.includes(doc.id)),
    [documents, selectedIds]
  );

  const selectedReadyDocIds = useMemo(
    () => selectedDocs.filter((d) => d.status === "ready").map((d) => d.doc_id),
    [selectedDocs]
  );

  const allVisibleSelected =
    visibleDocuments.length > 0 &&
    visibleDocuments.every((doc) => selectedIds.includes(doc.id));

  const toggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const toggleSelectAllVisible = () => {
    if (allVisibleSelected) {
      setSelectedIds((prev) =>
        prev.filter((id) => !visibleDocuments.some((doc) => doc.id === id))
      );
      return;
    }
    setSelectedIds((prev) => {
      const merged = new Set(prev);
      visibleDocuments.forEach((doc) => merged.add(doc.id));
      return Array.from(merged);
    });
  };

  const handleBulkDelete = async () => {
    if (selectedIds.length === 0) return;
    await onDeleteMany(selectedIds);
    setSelectedIds([]);
  };

  const handleBulkChat = () => {
    if (selectedReadyDocIds.length === 0) return;
    onChatWithMany(selectedReadyDocIds);
  };

  const handleBulkTag = () => {
    const tag = normalizeTag(bulkTag);
    if (!tag || selectedIds.length === 0) return;
    selectedIds.forEach((id) => addTag(id, tag));
    setBulkTag("");
  };

  const handleBulkPinToggle = () => {
    if (selectedIds.length === 0) return;
    const hasUnpinned = selectedIds.some((id) => !prefs[id]?.pinned);
    updatePrefs((prev) => {
      const next: PreferenceMap = { ...prev };
      selectedIds.forEach((id) => {
        const current = next[id] ?? { pinned: false, tags: [] };
        next[id] = { ...current, pinned: hasUnpinned };
      });
      return next;
    });
  };

  return (
    <div className="h-full overflow-y-auto scrollbar-thin p-4 sm:p-6">
      <div className="max-w-6xl mx-auto space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-slate-100 mb-1">
            Document Library
          </h2>
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Upload files, inspect metadata, launch focused chats, and manage tags.
          </p>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-5 gap-2.5">
          <div className="panel-glass rounded-2xl p-3">
            <p className="text-[11px] uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Total Docs
            </p>
            <p className="text-xl font-bold text-slate-900 dark:text-slate-100">{documents.length}</p>
          </div>
          <div className="panel-glass rounded-2xl p-3">
            <p className="text-[11px] uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Ready
            </p>
            <p className="text-xl font-bold text-emerald-600 dark:text-emerald-400">{stats.ready}</p>
          </div>
          <div className="panel-glass rounded-2xl p-3">
            <p className="text-[11px] uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Pinned
            </p>
            <p className="text-xl font-bold text-amber-600 dark:text-amber-400">{stats.pinned}</p>
          </div>
          <div className="panel-glass rounded-2xl p-3">
            <p className="text-[11px] uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Pages
            </p>
            <p className="text-xl font-bold text-slate-900 dark:text-slate-100">{stats.pages}</p>
          </div>
          <div className="panel-glass rounded-2xl p-3">
            <p className="text-[11px] uppercase tracking-[0.14em] text-slate-500 dark:text-slate-400">
              Chunks
            </p>
            <p className="text-xl font-bold text-slate-900 dark:text-slate-100">{stats.chunks}</p>
          </div>
        </div>

        <UploadDropzone onUpload={onUpload} uploading={uploading} />

        <div className="panel-glass rounded-2xl p-3.5 space-y-3">
          <div className="flex flex-col lg:flex-row gap-2.5 lg:items-center">
            <div className="relative flex-1">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search by file name or tag..."
                className="w-full pl-9 pr-3 py-2 rounded-xl bg-white/80 dark:bg-slate-900/70 border border-slate-300/80 dark:border-slate-700 text-sm outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>

            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400 px-2 py-1">
                <Filter size={12} />
                Status
              </span>
              <div className="flex items-center gap-1 bg-slate-100 dark:bg-slate-800 p-1 rounded-xl">
                {(["all", "ready", "ingesting", "error"] as const).map((value) => (
                  <button
                    key={value}
                    onClick={() => setStatusFilter(value)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-medium transition-all ${
                      statusFilter === value
                        ? "bg-white dark:bg-slate-700 text-slate-900 dark:text-slate-100"
                        : "text-slate-500 dark:text-slate-400"
                    }`}
                  >
                    {value}
                  </button>
                ))}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400 px-2 py-1">
                <ArrowUpDown size={12} />
                Sort
              </span>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as SortBy)}
                className="px-2.5 py-2 rounded-xl bg-white/80 dark:bg-slate-900/70 border border-slate-300/80 dark:border-slate-700 text-sm"
              >
                <option value="newest">Newest</option>
                <option value="oldest">Oldest</option>
                <option value="name">Name A-Z</option>
                <option value="chunks">Most chunks</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Showing {visibleDocuments.length} of {documents.length} documents
              {stats.ingesting > 0 ? ` • ${stats.ingesting} ingesting` : ""}
            </p>
            {visibleDocuments.length > 0 && (
              <button
                onClick={toggleSelectAllVisible}
                className="text-xs px-2.5 py-1.5 rounded-lg border border-slate-300/80 dark:border-slate-700 hover:border-primary-300 text-slate-600 dark:text-slate-300"
              >
                {allVisibleSelected ? "Deselect all visible" : "Select all visible"}
              </button>
            )}
          </div>
        </div>

        {selectedIds.length > 0 && (
          <div className="panel-glass rounded-2xl p-3.5 space-y-2">
            <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
              {selectedIds.length} selected
            </p>
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={handleBulkChat}
                disabled={selectedReadyDocIds.length === 0}
                className="px-3 py-1.5 rounded-lg text-xs font-medium bg-primary-600 text-white disabled:opacity-50"
              >
                Chat with selected ({selectedReadyDocIds.length} ready)
              </button>
              <button
                onClick={handleBulkDelete}
                className="px-3 py-1.5 rounded-lg text-xs font-medium bg-rose-600 text-white"
              >
                Delete selected
              </button>
              <button
                onClick={handleBulkPinToggle}
                className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium bg-amber-100 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300"
              >
                <Star size={12} />
                Toggle pin
              </button>
              <div className="flex items-center gap-1.5">
                <input
                  value={bulkTag}
                  onChange={(e) => setBulkTag(e.target.value)}
                  placeholder="tag name"
                  className="px-2.5 py-1.5 rounded-lg text-xs bg-white dark:bg-slate-800 border border-slate-300/80 dark:border-slate-700"
                />
                <button
                  onClick={handleBulkTag}
                  className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg text-xs bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300"
                >
                  <Tag size={12} />
                  Apply tag
                </button>
              </div>
            </div>
          </div>
        )}

        {documents.length === 0 ? (
          <EmptyState
            icon={<FolderOpen size={48} />}
            title="No documents yet"
            description="Upload your first PDF, TXT, or Markdown file to activate your knowledge workspace."
          />
        ) : visibleDocuments.length === 0 ? (
          <EmptyState
            icon={<Search size={42} />}
            title="No matches"
            description="Try a different search term, change filters, or clear the current sort/filter settings."
          />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5">
            {visibleDocuments.map((doc) => (
              <DocumentCard
                key={doc.id}
                doc={doc}
                onChatWith={onChatWith}
                onDelete={onDelete}
                selected={selectedIds.includes(doc.id)}
                onToggleSelect={toggleSelect}
                pinned={prefs[doc.id]?.pinned ?? false}
                onTogglePin={togglePin}
                tags={prefs[doc.id]?.tags ?? []}
                onAddTag={addTag}
                onRemoveTag={removeTag}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
