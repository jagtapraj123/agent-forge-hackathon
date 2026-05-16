import type { OrderStatus } from "@prisma/client";

export const ORDER_STATUSES: OrderStatus[] = [
  "ordered",
  "backorder",
  "available",
  "packed",
  "shipped",
  "delivered",
  "returned",
  "cancelled",
];

export const STATUS_LABELS: Record<OrderStatus, string> = {
  ordered: "Ordered",
  available: "Available",
  backorder: "Backorder",
  packed: "Packed",
  shipped: "Shipped",
  delivered: "Delivered",
  returned: "Returned",
  cancelled: "Cancelled",
};

/** Forward-only transitions; cancelled is allowed from any non-terminal state. */
export const ALLOWED_TRANSITIONS: Record<OrderStatus, OrderStatus[]> = {
  ordered: ["available", "backorder", "cancelled"],
  backorder: ["available", "cancelled"],
  available: ["packed", "cancelled"],
  packed: ["shipped", "cancelled"],
  shipped: ["delivered", "cancelled"],
  delivered: ["returned"],
  returned: [],
  cancelled: [],
};

export function getNextStatuses(current: OrderStatus): OrderStatus[] {
  return ALLOWED_TRANSITIONS[current];
}

export function canTransition(from: OrderStatus, to: OrderStatus): boolean {
  return ALLOWED_TRANSITIONS[from].includes(to);
}

export function statusBadgeClass(status: OrderStatus): string {
  const map: Record<OrderStatus, string> = {
    ordered: "badge-ordered",
    available: "badge-available",
    backorder: "badge-backorder",
    packed: "badge-packed",
    shipped: "badge-shipped",
    delivered: "badge-delivered",
    returned: "badge-returned",
    cancelled: "badge-cancelled",
  };
  return map[status];
}
