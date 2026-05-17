"use client";

import { FormEvent, useState } from "react";
import { SHIPPING_METHODS } from "@/lib/types";
import type { OrderDto } from "@/lib/types";

type Props = {
  onCreated: (order: OrderDto) => void;
};

type FormState = {
  customerName: string;
  customerEmail: string;
  shippingAddress: string;
  sku: string;
  quantity: string;
  unitPrice: string;
  shippingMethod: (typeof SHIPPING_METHODS)[number];
};

const emptyForm: FormState = {
  customerName: "",
  customerEmail: "",
  shippingAddress: "",
  sku: "",
  quantity: "1",
  unitPrice: "",
  shippingMethod: SHIPPING_METHODS[0],
};

export function CreateOrderForm({ onCreated }: Props) {
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const set = (patch: Partial<FormState>) =>
    setForm((f) => ({ ...f, ...patch }));

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    const quantity = parseInt(form.quantity.trim(), 10);
    const unitPrice = parseFloat(form.unitPrice.trim());

    if (!Number.isInteger(quantity) || quantity < 1) {
      setError("Quantity must be a whole number of at least 1.");
      setLoading(false);
      return;
    }
    if (!Number.isFinite(unitPrice) || unitPrice < 0) {
      setError("Unit price must be a valid number (e.g. 10 or 10.50).");
      setLoading(false);
      return;
    }

    try {
      // BUG(shadowpm-demo): wrong path — POST /api/orders is correct
      const res = await fetch("/api/orders", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          customerName: form.customerName,
          customerEmail: form.customerEmail,
          shippingAddress: form.shippingAddress,
          sku: form.sku,
          quantity,
          unitPrice,
          shippingMethod: form.shippingMethod,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error ?? "Failed to create order");
      }
      onCreated(data);
      setForm(emptyForm);
      setSuccess(`Order ${data.id.slice(-8).toUpperCase()} created.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Create failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form className="card" noValidate onSubmit={handleSubmit}>
      <h2 style={{ marginTop: 0, fontSize: "1.1rem" }}>New order</h2>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <div className="form-grid">
        <div className="field">
          <label htmlFor="customerName">Customer name</label>
          <input
            id="customerName"
            required
            value={form.customerName}
            onChange={(e) => set({ customerName: e.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="customerEmail">Email</label>
          <input
            id="customerEmail"
            type="email"
            required
            value={form.customerEmail}
            onChange={(e) => set({ customerEmail: e.target.value })}
          />
        </div>
        <div className="field" style={{ gridColumn: "1 / -1" }}>
          <label htmlFor="shippingAddress">Shipping address</label>
          <textarea
            id="shippingAddress"
            required
            rows={2}
            value={form.shippingAddress}
            onChange={(e) => set({ shippingAddress: e.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="sku">SKU</label>
          <input
            id="sku"
            required
            value={form.sku}
            onChange={(e) => set({ sku: e.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="quantity">Quantity</label>
          <input
            id="quantity"
            type="text"
            inputMode="numeric"
            required
            placeholder="1"
            value={form.quantity}
            onChange={(e) => set({ quantity: e.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="unitPrice">Unit price ($)</label>
          <input
            id="unitPrice"
            type="text"
            inputMode="decimal"
            required
            placeholder="10.00"
            value={form.unitPrice}
            onChange={(e) => set({ unitPrice: e.target.value })}
          />
        </div>
        <div className="field">
          <label htmlFor="shippingMethod">Shipping method</label>
          <select
            id="shippingMethod"
            value={form.shippingMethod}
            onChange={(e) =>
              set({
                shippingMethod: e.target.value as FormState["shippingMethod"],
              })
            }
          >
            {SHIPPING_METHODS.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div style={{ marginTop: "1rem" }}>
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? "Creating…" : "Create order"}
        </button>
      </div>
    </form>
  );
}
