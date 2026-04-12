import { Loader2 } from "lucide-react";
import clsx from "clsx";

export function LoadingSpinner({ className }: { className?: string }) {
  return <Loader2 className={clsx("animate-spin text-primary-500", className)} />;
}
