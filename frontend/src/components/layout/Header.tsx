import { useEffect, useState } from "react";
import { Wifi, WifiOff, Zap } from "lucide-react";
import { api } from "../../api/client";

interface Props {
  view: "chat" | "documents";
  documentsCount: number;
  readyCount: number;
}

export function Header({ view, documentsCount, readyCount }: Props) {
  const [healthy, setHealthy] = useState<boolean | null>(null);

  useEffect(() => {
    const check = () => {
      api
        .health()
        .then((data) => setHealthy(data.ok))
        .catch(() => setHealthy(false));
    };
    check();
    const interval = setInterval(check, 30000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="h-14 px-6 flex items-center justify-between border-b border-slate-200 dark:border-white/[0.06] bg-white dark:bg-[#0f1117]">
      <div>
        <h1 className="text-sm font-semibold text-slate-900 dark:text-white">
          {view === "chat" ? "Chat" : "Documents"}
        </h1>
        <p className="text-[11px] text-slate-400 dark:text-white/30">
          {view === "chat"
            ? "Ask questions, get cited answers"
            : `${readyCount} of ${documentsCount} ready`}
        </p>
      </div>
      <div className="flex items-center gap-2">
        <span className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-50 dark:bg-white/[0.04] border border-slate-100 dark:border-white/[0.06] text-[11px] text-slate-500 dark:text-white/30 font-medium">
          <Zap size={11} className="text-amber-500" />
          GPT-4o-mini
        </span>
        {healthy === null ? (
          <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-50 dark:bg-white/[0.04] border border-slate-100 dark:border-white/[0.06] text-[11px] text-slate-400">
            <span className="w-1.5 h-1.5 rounded-full bg-slate-300 animate-pulse" />
            Connecting
          </span>
        ) : healthy ? (
          <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-500/10 border border-emerald-100 dark:border-emerald-500/20 text-[11px] text-emerald-600 dark:text-emerald-400 font-medium">
            <Wifi size={11} />
            Connected
          </span>
        ) : (
          <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-rose-50 dark:bg-rose-500/10 border border-rose-100 dark:border-rose-500/20 text-[11px] text-rose-600 dark:text-rose-400 font-medium">
            <WifiOff size={11} />
            Offline
          </span>
        )}
      </div>
    </header>
  );
}
