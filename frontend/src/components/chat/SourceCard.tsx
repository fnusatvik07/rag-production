import { useState } from "react";
import { ChevronDown, ChevronRight, FileText } from "lucide-react";
import clsx from "clsx";
import type { Source } from "../../types";

interface Props {
  sources: Source[];
  selectedSourceKey?: string | null;
  onSourceSelect?: (source: Source) => void;
}

function getSourceKey(source: Source): string {
  return `${source.doc_id}:${source.page}:${source.chunk_index}`;
}

export function SourceCard({ sources, selectedSourceKey, onSourceSelect }: Props) {
  const [expanded, setExpanded] = useState(false);

  if (sources.length === 0) return null;

  return (
    <div className="mt-1">
      <button
        onClick={() => setExpanded(!expanded)}
        className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium text-slate-500 dark:text-white/40 hover:text-slate-700 dark:hover:text-white/60 hover:bg-slate-50 dark:hover:bg-white/[0.04] transition-colors"
      >
        {expanded ? <ChevronDown size={13} /> : <ChevronRight size={13} />}
        {sources.length} source{sources.length !== 1 ? "s" : ""} cited
      </button>
      {expanded && (
        <div className="mt-1.5 space-y-1.5 pl-1">
          {sources.map((s) => {
            const key = getSourceKey(s);
            const isSelected = selectedSourceKey === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => onSourceSelect?.(s)}
                className={clsx(
                  "w-full text-left p-3 rounded-xl border text-xs transition-all",
                  isSelected
                    ? "bg-blue-50 dark:bg-blue-500/10 border-blue-200 dark:border-blue-500/30 shadow-sm"
                    : "bg-slate-50 dark:bg-white/[0.03] border-slate-200 dark:border-white/[0.06] hover:border-blue-200 dark:hover:border-blue-500/20 hover:bg-blue-50/50 dark:hover:bg-blue-500/5"
                )}
              >
                <div className="flex items-center gap-2 mb-1.5">
                  <FileText size={11} className={isSelected ? "text-blue-600 dark:text-blue-400" : "text-slate-400 dark:text-white/30"} />
                  <span className={clsx("font-medium truncate", isSelected ? "text-blue-700 dark:text-blue-300" : "text-slate-700 dark:text-white/60")}>
                    {s.source}
                  </span>
                  <span className="text-slate-400 dark:text-white/25">p.{s.page}</span>
                  <span className={clsx(
                    "ml-auto tabular-nums font-medium",
                    s.score >= 0.9 && "text-emerald-600 dark:text-emerald-400",
                    s.score >= 0.7 && s.score < 0.9 && "text-blue-600 dark:text-blue-400",
                    s.score < 0.7 && "text-slate-400 dark:text-white/30"
                  )}>
                    {(s.score * 100).toFixed(0)}%
                  </span>
                </div>
                <p className="text-slate-500 dark:text-white/35 line-clamp-2 leading-relaxed">{s.text}</p>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
