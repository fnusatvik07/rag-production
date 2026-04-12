import { Sun, Moon } from "lucide-react";

interface Props {
  dark: boolean;
  toggle: () => void;
}

export function ThemeToggle({ dark, toggle }: Props) {
  return (
    <button
      onClick={toggle}
      className="p-2 rounded-xl text-slate-500 dark:text-slate-300 hover:bg-slate-200/80 dark:hover:bg-slate-700/70 transition-colors"
      title={dark ? "Switch to light mode" : "Switch to dark mode"}
    >
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}
