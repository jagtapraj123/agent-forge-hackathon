export const ORDER_STATUSES = [
  "ordered",
  "available",
  "backorder",
  "packed",
  "shipped",
  "delivered",
  "returned",
  "cancelled",
] as const;

export type OrderStatus = (typeof ORDER_STATUSES)[number];

export type Order = {
  id: string;
  customerName: string;
  customerEmail: string;
  shippingAddress: string;
  sku: string;
  quantity: number;
  unitPrice: number;
  shippingMethod: string;
  status: OrderStatus;
  createdAt: Date;
  updatedAt: Date;
};

export type OrderDto = Order & { lineTotal: number };

export function toOrderDto(order: Order): OrderDto {
  return {
    ...order,
    lineTotal: order.quantity * order.unitPrice,
  };
}

export type CreateOrderInput = {
  customerName: string;
  customerEmail: string;
  shippingAddress: string;
  sku: string;
  quantity: number;
  unitPrice: number;
  shippingMethod: string;
};

export type OrderFilters = {
  status?: OrderStatus;
  customer?: string;
  dateFrom?: string;
  dateTo?: string;
};

export const SHIPPING_METHODS = [
  "Standard",
  "Express",
  "Overnight",
  "Pickup",
] as const;
