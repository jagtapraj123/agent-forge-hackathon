import type { OrderStatus, Prisma } from "@prisma/client";
import { prisma } from "./prisma";
import type { CreateOrderInput, OrderFilters } from "./types";
import { toOrderDto } from "./types";

function buildWhere(filters: OrderFilters): Prisma.OrderWhereInput {
  const where: Prisma.OrderWhereInput = {};

  if (filters.status) {
    where.status = filters.status;
  }

  if (filters.customer?.trim()) {
    where.customerName = {
      contains: filters.customer.trim(),
    };
  }

  if (filters.dateFrom || filters.dateTo) {
    where.createdAt = {};
    if (filters.dateFrom) {
      where.createdAt.gte = new Date(`${filters.dateFrom}T00:00:00.000Z`);
    }
    if (filters.dateTo) {
      where.createdAt.lte = new Date(`${filters.dateTo}T23:59:59.999Z`);
    }
  }

  return where;
}

export async function listOrders(filters: OrderFilters = {}) {
  const orders = await prisma.order.findMany({
    where: buildWhere(filters),
    orderBy: { createdAt: "desc" },
  });
  return orders.map(toOrderDto);
}

export async function getOrder(id: string) {
  const order = await prisma.order.findUnique({ where: { id } });
  return order ? toOrderDto(order) : null;
}

export async function createOrder(input: CreateOrderInput) {
  const order = await prisma.order.create({
    data: {
      customerName: input.customerName.trim(),
      customerEmail: input.customerEmail.trim(),
      shippingAddress: input.shippingAddress.trim(),
      sku: input.sku.trim(),
      quantity: input.quantity,
      unitPrice: input.unitPrice,
      shippingMethod: input.shippingMethod,
      status: "ordered",
    },
  });
  return toOrderDto(order);
}

export async function updateOrderStatus(id: string, status: OrderStatus) {
  const order = await prisma.order.update({
    where: { id },
    data: { status },
  });
  return toOrderDto(order);
}
