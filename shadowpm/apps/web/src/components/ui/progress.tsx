import { cn } from "@/lib/utils";
import type { TicketStatus } from "@/lib/types";

const stageOrder: TicketStatus[] = [
  "new",
  "triaged",
  "reproduced",
  "patched",
  "deployed",
];

export function PipelineProgress({ status }: { status: TicketStatus }) {
  if (status === "failed") {
    return (
      <div className="h-1.5 w-full rounded-full bg-red-500/30">
        <div className="h-full w-full rounded-full bg-red-500" />
      </div>
    );
  }

  const idx = stageOrder.indexOf(status);
  const pct = idx < 0 ? 0 : ((idx + 1) / stageOrder.length) * 100;

  return (
    <div className="h-1.5 w-full rounded-full bg-border overflow-hidden">
      <div
        className="h-full rounded-full bg-gradient-to-r from-accent to-emerald-500 transition-all duration-500"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
