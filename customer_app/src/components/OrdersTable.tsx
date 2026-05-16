"use client";

import type { OrderDto } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

function formatMoney(n: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
  }).format(n);
}

function formatDate(iso: string) {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

type Props = {
  orders: OrderDto[];
  onSelect: (order: OrderDto) => void;
  emptyMessage?: string;
};

export function OrdersTable({
  orders,
  onSelect,
  emptyMessage = "No orders yet.",
}: Props) {
  if (orders.length === 0) {
    return <p className="empty card">{emptyMessage}</p>;
  }

  return (
    <div className="card table-wrap">
      <table>
        <thead>
          <tr>
            <th>Order</th>
            <th>Customer</th>
            <th>SKU</th>
            <th>Qty</th>
            <th>Total</th>
            <th>Status</th>
            <th>Created</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => (
            <tr key={order.id} onClick={() => onSelect(order)}>
              <td>{order.id.slice(-8).toUpperCase()}</td>
              <td>{order.customerName}</td>
              <td>{order.sku}</td>
              <td>{order.quantity}</td>
              <td>{formatMoney(order.lineTotal)}</td>
              <td>
                <StatusBadge status={order.status} />
              </td>
              <td>{formatDate(order.createdAt.toString())}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
