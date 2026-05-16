"use client";

import { useState } from "react";
import { OrderDetailModal } from "@/components/OrderDetailModal";
import { OrderFilters } from "@/components/OrderFilters";
import { OrdersTable } from "@/components/OrdersTable";
import { SiteHeader } from "@/components/SiteHeader";
import { useOrders } from "@/hooks/useOrders";
import type { OrderDto } from "@/lib/types";

export default function WarehousePage() {
  const {
    orders,
    loading,
    error,
    draftFilters,
    setDraftFilters,
    applyFilters,
    clearFilters,
    upsertOrder,
  } = useOrders();

  const [selected, setSelected] = useState<OrderDto | null>(null);

  return (
    <>
      <SiteHeader active="warehouse" />
      <main className="container">
        <h1 className="page-title">Warehouse</h1>
        <p className="page-subtitle">
          Process the order queue. Status can only move forward (or cancel) from
          the current step.
        </p>

        <OrderFilters
          values={draftFilters}
          onChange={setDraftFilters}
          onApply={applyFilters}
          onClear={clearFilters}
        />

        {error && <div className="alert alert-error">{error}</div>}
        {loading ? (
          <p className="empty card">Loading orders…</p>
        ) : (
          <OrdersTable
            orders={orders}
            onSelect={setSelected}
            emptyMessage="No orders in the queue for these filters."
          />
        )}
      </main>

      {selected && (
        <OrderDetailModal
          order={selected}
          onClose={() => setSelected(null)}
          onUpdated={(order) => {
            upsertOrder(order);
            setSelected(order);
          }}
          allowStatusUpdate
        />
      )}
    </>
  );
}
