import { useState, useEffect } from "react";
import { Sparkles } from "lucide-react";
import { api } from "../../api/client";

interface Props {
  docIds: string[];
  onSelect: (question: string) => void;
}

export function SmartSuggestions({ docIds, onSelect }: Props) {
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .suggestions(docIds.length > 0 ? docIds : undefined)
      .then((data) => setSuggestions(data.suggestions))
      .catch(() => setSuggestions([]))
      .finally(() => setLoading(false));
  }, [docIds]);

  if (loading) {
    return (
      <div className="flex flex-wrap gap-2 justify-center">
        {[1, 2, 3, 4].map((i) => (
          <div
            key={i}
            className="h-9 w-48 rounded-xl bg-slate-100 dark:bg-white/[0.04] animate-pulse"
          />
        ))}
      </div>
    );
  }

  if (suggestions.length === 0) return null;

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-1.5 justify-center text-xs text-slate-400 dark:text-white/30">
        <Sparkles size={12} />
        <span>Suggested questions</span>
      </div>
      <div className="flex flex-wrap gap-2 justify-center max-w-lg">
        {suggestions.map((s, i) => (
          <button
            key={i}
            onClick={() => onSelect(s)}
            className="px-3.5 py-2 text-sm rounded-xl bg-white dark:bg-white/[0.03] text-slate-600 dark:text-white/50 border border-slate-200 dark:border-white/[0.08] hover:border-blue-300 dark:hover:border-blue-500/30 hover:text-blue-700 dark:hover:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-500/5 transition-all shadow-sm"
          >
            {s}
          </button>
        ))}
      </div>
    </div>
  );
}
