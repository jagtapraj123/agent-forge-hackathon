"use client";

import { useState } from "react";
import { CreateOrderForm } from "@/components/CreateOrderForm";
import { OrderDetailModal } from "@/components/OrderDetailModal";
import { OrderFilters } from "@/components/OrderFilters";
import { OrdersTable } from "@/components/OrdersTable";
import { SiteHeader } from "@/components/SiteHeader";
import { useOrders } from "@/hooks/useOrders";
import type { OrderDto } from "@/lib/types";

export default function SalesPage() {
  const {
    orders,
    loading,
    error,
    draftFilters,
    setDraftFilters,
    applyFilters,
    clearFilters,
    upsertOrder,
    prependOrder,
  } = useOrders();

  const [selected, setSelected] = useState<OrderDto | null>(null);

  return (
    <>
      <SiteHeader active="sales" />
      <main className="container">
        <h1 className="page-title">Sales</h1>
        <p className="page-subtitle">
          Create orders for customers. Warehouse staff will fulfill and update
          status.
        </p>

        <CreateOrderForm onCreated={prependOrder} />

        <section className="section-gap">
          <h2 style={{ fontSize: "1.15rem", marginBottom: "0.75rem" }}>
            All orders
          </h2>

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
              emptyMessage="No orders match your filters."
            />
          )}
        </section>
      </main>

      {selected && (
        <OrderDetailModal
          order={selected}
          onClose={() => setSelected(null)}
          onUpdated={(order) => {
            upsertOrder(order);
            setSelected(order);
          }}
          allowStatusUpdate={false}
        />
      )}
    </>
  );
}
