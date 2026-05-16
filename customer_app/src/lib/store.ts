import { SEED_ORDERS } from "./seed-data";
import type { Order } from "./types";

const globalStore = globalThis as unknown as { orderflowOrders?: Order[] };

function clone(order: Order): Order {
  return {
    ...order,
    createdAt: new Date(order.createdAt),
    updatedAt: new Date(order.updatedAt),
  };
}

function getStore(): Order[] {
  if (!globalStore.orderflowOrders) {
    globalStore.orderflowOrders = SEED_ORDERS.map(clone);
  }
  return globalStore.orderflowOrders;
}

export function listAllOrders(): Order[] {
  return getStore().map(clone);
}

export function findOrder(id: string): Order | undefined {
  const order = getStore().find((o) => o.id === id);
  return order ? clone(order) : undefined;
}

export function insertOrder(order: Order): Order {
  const store = getStore();
  store.unshift(clone(order));
  return clone(order);
}

export function replaceOrder(order: Order): Order {
  const store = getStore();
  const idx = store.findIndex((o) => o.id === order.id);
  if (idx === -1) {
    store.unshift(clone(order));
  } else {
    store[idx] = clone(order);
  }
  return clone(order);
}

export function newOrderId(): string {
  return `ord_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`;
}
