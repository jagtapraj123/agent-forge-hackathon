"use client";

import { useCallback, useEffect, useState } from "react";
import type { FilterValues } from "@/components/OrderFilters";
import type { OrderDto } from "@/lib/types";

const emptyFilters: FilterValues = {
  status: "",
  customer: "",
  dateFrom: "",
  dateTo: "",
};

function buildQuery(filters: FilterValues): string {
  const params = new URLSearchParams();
  if (filters.status) params.set("status", filters.status);
  if (filters.customer.trim()) params.set("customer", filters.customer.trim());
  if (filters.dateFrom) params.set("dateFrom", filters.dateFrom);
  if (filters.dateTo) params.set("dateTo", filters.dateTo);
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export function useOrders(initialFilters: FilterValues = emptyFilters) {
  const [draftFilters, setDraftFilters] = useState(initialFilters);
  const [appliedFilters, setAppliedFilters] = useState(initialFilters);
  const [orders, setOrders] = useState<OrderDto[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchOrders = useCallback(async (filters: FilterValues) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`/api/orders${buildQuery(filters)}`);
      const data = await res.json();
      if (!res.ok) throw new Error(data.error ?? "Failed to load orders");
      setOrders(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Load failed");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchOrders(appliedFilters);
  }, [appliedFilters, fetchOrders]);

  function applyFilters() {
    setAppliedFilters({ ...draftFilters });
  }

  function clearFilters() {
    setDraftFilters(emptyFilters);
    setAppliedFilters(emptyFilters);
  }

  function upsertOrder(order: OrderDto) {
    setOrders((prev) => {
      const idx = prev.findIndex((o) => o.id === order.id);
      if (idx === -1) return [order, ...prev];
      const next = [...prev];
      next[idx] = order;
      return next;
    });
  }

  function prependOrder(order: OrderDto) {
    setOrders((prev) => [order, ...prev]);
  }

  return {
    orders,
    loading,
    error,
    draftFilters,
    setDraftFilters,
    applyFilters,
    clearFilters,
    upsertOrder,
    prependOrder,
    refresh: () => fetchOrders(appliedFilters),
  };
}
