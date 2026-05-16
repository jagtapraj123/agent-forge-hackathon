import type { OrderStatus } from "@/lib/types";
import { STATUS_LABELS, statusBadgeClass } from "@/lib/statuses";

export function StatusBadge({ status }: { status: OrderStatus }) {
  return (
    <span className={`badge ${statusBadgeClass(status)}`}>
      {STATUS_LABELS[status]}
    </span>
  );
}
