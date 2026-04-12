import {
  FileText,
  MessageSquare,
  Trash2,
  CheckCircle,
  AlertCircle,
  Loader2,
  Star,
  Plus,
  X,
} from "lucide-react";
import clsx from "clsx";
import { useState } from "react";
import type { DocumentMeta } from "../../types";
import { formatFileSize, formatRelativeTime } from "../../utils/formatters";
import { DocumentInsights } from "./DocumentInsights";

interface Props {
  doc: DocumentMeta;
  onChatWith: (docId: string) => void;
  onDelete: (id: string) => void;
  selected: boolean;
  onToggleSelect: (id: string) => void;
  pinned: boolean;
  onTogglePin: (id: string) => void;
  tags: string[];
  onAddTag: (id: string, tag: string) => void;
  onRemoveTag: (id: string, tag: string) => void;
}

export function DocumentCard({
  doc,
  onChatWith,
  onDelete,
  selected,
  onToggleSelect,
  pinned,
  onTogglePin,
  tags,
  onAddTag,
  onRemoveTag,
}: Props) {
  const [tagInput, setTagInput] = useState("");

  const submitTag = () => {
    const normalized = tagInput.trim();
    if (!normalized) return;
    onAddTag(doc.id, normalized);
    setTagInput("");
  };

  return (
    <div
      className={clsx(
        "group relative panel-glass rounded-3xl p-4 sm:p-5 hover:shadow-glow-sm transition-all animate-fade-in",
        selected && "ring-2 ring-primary-500/70"
      )}
    >
      <div className="absolute top-3 left-3 flex items-center gap-1.5">
        <button
          onClick={() => onToggleSelect(doc.id)}
          className={clsx(
            "w-5 h-5 rounded-md border flex items-center justify-center text-[10px] font-bold transition-all",
            selected
              ? "bg-primary-600 border-primary-600 text-white"
              : "bg-white dark:bg-slate-900 border-slate-300 dark:border-slate-700 text-transparent"
          )}
          title={selected ? "Deselect" : "Select"}
        >
          ✓
        </button>
        <button
          onClick={() => onTogglePin(doc.id)}
          className={clsx(
            "p-1 rounded-lg transition-all",
            pinned
              ? "text-amber-500 bg-amber-50 dark:bg-amber-950/40"
              : "text-slate-400 hover:text-amber-500 hover:bg-amber-50 dark:hover:bg-amber-950/30"
          )}
          title={pinned ? "Unpin" : "Pin"}
        >
          <Star size={14} className={pinned ? "fill-current" : ""} />
        </button>
      </div>

      <div className="absolute top-3.5 right-3.5">
        {doc.status === "ready" && <CheckCircle size={17} className="text-emerald-500" />}
        {doc.status === "ingesting" && (
          <Loader2 size={17} className="text-amber-500 animate-spin" />
        )}
        {doc.status === "error" && <AlertCircle size={17} className="text-rose-500" />}
      </div>

      <div className="flex items-start gap-3 mb-3.5 mt-5">
        <div className="p-2.5 rounded-2xl bg-primary-100 dark:bg-primary-950/60">
          <FileText size={20} className="text-primary-700 dark:text-primary-300" />
        </div>
        <div className="min-w-0 flex-1">
          <h3 className="text-sm sm:text-base font-semibold text-slate-900 dark:text-slate-100 truncate pr-7">
            {doc.original_name}
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            {formatRelativeTime(doc.upload_time)}
          </p>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 mb-3.5">
        <span className="text-xs px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
          {doc.page_count} pages
        </span>
        <span className="text-xs px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
          {doc.chunk_count} chunks
        </span>
        <span className="text-xs px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
          {formatFileSize(doc.file_size)}
        </span>
      </div>

      <div className="mb-3 space-y-1.5">
        {tags.length > 0 && (
          <div className="flex flex-wrap gap-1.5">
            {tags.map((tag) => (
              <span
                key={tag}
                className="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-full bg-primary-100/80 dark:bg-primary-950/50 text-primary-700 dark:text-primary-300"
              >
                {tag}
                <button
                  onClick={() => onRemoveTag(doc.id, tag)}
                  className="hover:text-rose-500"
                  title="Remove tag"
                >
                  <X size={11} />
                </button>
              </span>
            ))}
          </div>
        )}
        <div className="flex items-center gap-1.5">
          <input
            value={tagInput}
            onChange={(e) => setTagInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                submitTag();
              }
            }}
            placeholder="Add tag"
            className="flex-1 px-2.5 py-1.5 rounded-lg text-xs bg-white dark:bg-slate-800 border border-slate-300/80 dark:border-slate-700"
          />
          <button
            onClick={submitTag}
            className="p-1.5 rounded-lg text-slate-500 hover:text-primary-700 hover:bg-primary-50 dark:hover:bg-primary-950/30"
            title="Add tag"
          >
            <Plus size={13} />
          </button>
        </div>
      </div>

      <div className="flex items-center gap-2">
        <button
          onClick={() => onChatWith(doc.doc_id)}
          disabled={doc.status !== "ready"}
          className={clsx(
            "flex-1 flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold transition-all",
            doc.status === "ready"
              ? "bg-gradient-to-r from-primary-500 to-primary-700 text-white hover:from-primary-600 hover:to-primary-800"
              : "bg-slate-200/70 dark:bg-slate-800 text-slate-400 cursor-not-allowed"
          )}
        >
          <MessageSquare size={13} />
          Chat with this doc
        </button>
        <button
          onClick={() => onDelete(doc.id)}
          className="p-2 rounded-xl text-slate-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition-all"
        >
          <Trash2 size={14} />
        </button>
      </div>

      {doc.status === "ready" && <DocumentInsights docId={doc.id} />}
    </div>
  );
}
