import type { CreateOrderInput, OrderFilters, OrderStatus } from "./types";
import { findOrder, insertOrder, listAllOrders, newOrderId, replaceOrder } from "./store";
import { toOrderDto } from "./types";

function matchesFilters(
  order: ReturnType<typeof listAllOrders>[number],
  filters: OrderFilters,
): boolean {
  if (filters.status && order.status !== filters.status) return false;

  if (filters.customer?.trim()) {
    const q = filters.customer.trim().toLowerCase();
    if (!order.customerName.toLowerCase().includes(q)) return false;
  }

  if (filters.dateFrom) {
    const from = new Date(`${filters.dateFrom}T00:00:00.000Z`);
    if (order.createdAt < from) return false;
  }

  if (filters.dateTo) {
    const to = new Date(`${filters.dateTo}T23:59:59.999Z`);
    if (order.createdAt > to) return false;
  }

  return true;
}

export async function listOrders(filters: OrderFilters = {}) {
  const orders = listAllOrders()
    .filter((o) => matchesFilters(o, filters))
    .sort((a, b) => b.createdAt.getTime() - a.createdAt.getTime());
  return orders.map(toOrderDto);
}

export async function getOrder(id: string) {
  const order = findOrder(id);
  return order ? toOrderDto(order) : null;
}

export async function createOrder(input: CreateOrderInput) {
  const now = new Date();
  const order = insertOrder({
    id: newOrderId(),
    customerName: input.customerName.trim(),
    customerEmail: input.customerEmail.trim(),
    shippingAddress: input.shippingAddress.trim(),
    sku: input.sku.trim(),
    quantity: input.quantity,
    unitPrice: input.unitPrice,
    shippingMethod: input.shippingMethod,
    status: "ordered",
    createdAt: now,
    updatedAt: now,
  });
  return toOrderDto(order);
}

export async function updateOrderStatus(id: string, status: OrderStatus) {
  const existing = findOrder(id);
  if (!existing) {
    throw new Error("Order not found");
  }
  existing.status = status;
  existing.updatedAt = new Date();
  return toOrderDto(replaceOrder(existing));
}
