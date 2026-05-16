import type { OrderStatus } from "@prisma/client";
import { STATUS_LABELS, statusBadgeClass } from "@/lib/statuses";

export function StatusBadge({ status }: { status: OrderStatus }) {
  return (
    <span className={`badge ${statusBadgeClass(status)}`}>
      {STATUS_LABELS[status]}
    </span>
  );
}
