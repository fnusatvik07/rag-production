import { useState } from "react";
import { BookOpen, Tag } from "lucide-react";
import { api } from "../../api/client";
import type { DocumentInsights as InsightsType } from "../../types";
import { LoadingSpinner } from "../common/LoadingSpinner";

interface Props {
  docId: string;
}

const TOPIC_COLORS = [
  "bg-primary-100 text-primary-800 dark:bg-primary-900/40 dark:text-primary-200",
  "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/40 dark:text-emerald-200",
  "bg-amber-100 text-amber-700 dark:bg-amber-900/40 dark:text-amber-200",
  "bg-sky-100 text-sky-700 dark:bg-sky-900/40 dark:text-sky-200",
  "bg-orange-100 text-orange-700 dark:bg-orange-900/40 dark:text-orange-200",
];

export function DocumentInsights({ docId }: Props) {
  const [insights, setInsights] = useState<InsightsType | null>(null);
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false);

  const load = async () => {
    if (loaded) return;
    setLoading(true);
    try {
      const data = await api.insights(docId);
      setInsights(data);
      setLoaded(true);
    } catch {
      setInsights(null);
    } finally {
      setLoading(false);
    }
  };

  if (!loaded && !loading) {
    return (
      <button
        onClick={load}
        className="mt-3 text-xs font-medium text-primary-700 dark:text-primary-300 hover:underline"
      >
        View AI Insights
      </button>
    );
  }

  if (loading) {
    return (
      <div className="mt-3 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
        <LoadingSpinner className="w-3.5 h-3.5" />
        Generating insights...
      </div>
    );
  }

  if (!insights) return null;

  return (
    <div className="mt-3 p-3 rounded-2xl bg-slate-100/80 dark:bg-slate-800/75 border border-slate-200/80 dark:border-slate-700 animate-fade-in space-y-2">
      <div className="flex items-start gap-2 text-xs text-slate-700 dark:text-slate-300">
        <BookOpen size={14} className="flex-shrink-0 mt-0.5" />
        <p>{insights.summary}</p>
      </div>
      {insights.key_topics.length > 0 && (
        <div className="flex items-center gap-1.5 flex-wrap">
          <Tag size={12} className="text-slate-500" />
          {insights.key_topics.map((topic, i) => (
            <span
              key={i}
              className={`text-xs px-2 py-0.5 rounded-full ${TOPIC_COLORS[i % TOPIC_COLORS.length]}`}
            >
              {topic}
            </span>
          ))}
        </div>
      )}
      <div className="text-xs text-slate-500 dark:text-slate-400">
        {insights.stats.pages} pages • {insights.stats.chunks} chunks indexed
      </div>
    </div>
  );
}
