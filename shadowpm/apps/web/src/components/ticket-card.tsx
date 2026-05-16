import Link from "next/link";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PipelineProgress } from "@/components/ui/progress";
import type { TicketRow } from "@/lib/types";
import { formatRelative } from "@/lib/utils";

export function TicketCard({ ticket }: { ticket: TicketRow }) {
  const preview =
    ticket.raw_text.length > 120
      ? `${ticket.raw_text.slice(0, 120)}…`
      : ticket.raw_text;

  return (
    <Link href={`/tickets/${ticket.id}`}>
      <Card className="p-3 hover:border-accent/50 transition-colors cursor-pointer h-full flex flex-col gap-2">
        <div className="flex items-start justify-between gap-2">
          <Badge status={ticket.status}>{ticket.status}</Badge>
          <span className="text-[10px] text-muted uppercase">{ticket.source}</span>
        </div>
        <p className="text-sm text-foreground/90 line-clamp-3 flex-1">{preview}</p>
        {ticket.classification && (
          <p className="text-xs text-muted truncate">{ticket.classification}</p>
        )}
        <PipelineProgress status={ticket.status} />
        <p className="text-[10px] text-muted">{formatRelative(ticket.updated_at)}</p>
      </Card>
    </Link>
  );
}
