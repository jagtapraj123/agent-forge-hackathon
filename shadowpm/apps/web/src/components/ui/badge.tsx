import { cn } from "@/lib/utils";
import type { TicketStatus } from "@/lib/types";

const statusStyles: Record<TicketStatus, string> = {
  new: "bg-slate-500/20 text-slate-300 border-slate-500/40",
  triaged: "bg-blue-500/20 text-blue-300 border-blue-500/40",
  reproduced: "bg-amber-500/20 text-amber-300 border-amber-500/40",
  patched: "bg-violet-500/20 text-violet-300 border-violet-500/40",
  deployed: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
  failed: "bg-red-500/20 text-red-300 border-red-500/40",
};

export function Badge({
  status,
  className,
  children,
}: {
  status?: TicketStatus;
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize",
        status ? statusStyles[status] : "bg-slate-500/20 text-slate-300 border-slate-500/40",
        className
      )}
    >
      {children}
    </span>
  );
}
