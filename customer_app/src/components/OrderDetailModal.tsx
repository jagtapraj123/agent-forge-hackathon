"use client";

import { useState } from "react";
import type { OrderStatus } from "@prisma/client";
import {
  getNextStatuses,
  STATUS_LABELS,
} from "@/lib/statuses";
import type { OrderDto } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

function formatMoney(n: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(n);
}

type Props = {
  order: OrderDto;
  onClose: () => void;
  onUpdated: (order: OrderDto) => void;
  allowStatusUpdate: boolean;
};

export function OrderDetailModal({
  order: initial,
  onClose,
  onUpdated,
  allowStatusUpdate,
}: Props) {
  const [order, setOrder] = useState(initial);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const nextStatuses = getNextStatuses(order.status);

  async function updateStatus(status: OrderStatus) {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/orders/${order.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error ?? "Failed to update status");
      }
      setOrder(data);
      onUpdated(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="overlay" onClick={onClose} role="presentation">
      <div
        className="modal"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-labelledby="order-detail-title"
      >
        <div className="modal-header">
          <div>
            <h2 id="order-detail-title">Order {order.id.slice(-8).toUpperCase()}</h2>
            <StatusBadge status={order.status} />
          </div>
          <button type="button" className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <div className="detail-grid">
          <DetailRow label="Customer" value={order.customerName} />
          <DetailRow label="Email" value={order.customerEmail} />
          <DetailRow label="Address" value={order.shippingAddress} />
          <DetailRow label="SKU" value={order.sku} />
          <DetailRow label="Quantity" value={String(order.quantity)} />
          <DetailRow label="Unit price" value={formatMoney(order.unitPrice)} />
          <DetailRow label="Line total" value={formatMoney(order.lineTotal)} />
          <DetailRow label="Shipping" value={order.shippingMethod} />
          <DetailRow
            label="Created"
            value={new Date(order.createdAt).toLocaleString()}
          />
        </div>

        {allowStatusUpdate && nextStatuses.length > 0 && (
          <div>
            <p style={{ margin: "0 0 0.5rem", fontWeight: 600 }}>
              Update status (forward only)
            </p>
            <div className="status-actions">
              {nextStatuses.map((status) => (
                <button
                  key={status}
                  type="button"
                  className="btn btn-primary"
                  disabled={loading}
                  onClick={() => updateStatus(status)}
                >
                  → {STATUS_LABELS[status]}
                </button>
              ))}
            </div>
          </div>
        )}

        {allowStatusUpdate && nextStatuses.length === 0 && (
          <p style={{ color: "var(--muted)", margin: 0 }}>
            This order is in a final state and cannot be updated further.
          </p>
        )}

        {!allowStatusUpdate && (
          <p style={{ color: "var(--muted)", margin: 0 }}>
            Status updates are handled in the Warehouse view.
          </p>
        )}
      </div>
    </div>
  );
}

function DetailRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="detail-row">
      <span>{label}</span>
      <span>{value}</span>
    </div>
  );
}
