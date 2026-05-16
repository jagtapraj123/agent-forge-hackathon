"use client";

import type { OrderStatus } from "@prisma/client";
import { ORDER_STATUSES, STATUS_LABELS } from "@/lib/statuses";

export type FilterValues = {
  status: string;
  customer: string;
  dateFrom: string;
  dateTo: string;
};

type Props = {
  values: FilterValues;
  onChange: (values: FilterValues) => void;
  onApply: () => void;
  onClear: () => void;
};

export function OrderFilters({ values, onChange, onApply, onClear }: Props) {
  const set = (patch: Partial<FilterValues>) =>
    onChange({ ...values, ...patch });

  return (
    <div className="filters card">
      <div className="field">
        <label htmlFor="filter-status">Status</label>
        <select
          id="filter-status"
          value={values.status}
          onChange={(e) => set({ status: e.target.value })}
        >
          <option value="">All statuses</option>
          {ORDER_STATUSES.map((s) => (
            <option key={s} value={s}>
              {STATUS_LABELS[s as OrderStatus]}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="filter-customer">Customer</label>
        <input
          id="filter-customer"
          type="text"
          placeholder="Search name..."
          value={values.customer}
          onChange={(e) => set({ customer: e.target.value })}
        />
      </div>
      <div className="field">
        <label htmlFor="filter-from">From date</label>
        <input
          id="filter-from"
          type="date"
          value={values.dateFrom}
          onChange={(e) => set({ dateFrom: e.target.value })}
        />
      </div>
      <div className="field">
        <label htmlFor="filter-to">To date</label>
        <input
          id="filter-to"
          type="date"
          value={values.dateTo}
          onChange={(e) => set({ dateTo: e.target.value })}
        />
      </div>
      <button type="button" className="btn btn-primary" onClick={onApply}>
        Apply filters
      </button>
      <button type="button" className="btn btn-secondary" onClick={onClear}>
        Clear
      </button>
    </div>
  );
}
