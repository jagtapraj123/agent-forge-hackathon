import type { OrderStatus } from "@/lib/types";
import { NextRequest, NextResponse } from "next/server";
import { createOrder, listOrders } from "@/lib/orders";
import { ORDER_STATUSES } from "@/lib/statuses";
import type { CreateOrderInput } from "@/lib/types";

export async function GET(request: NextRequest) {
  const { searchParams } = request.nextUrl;
  const statusParam = searchParams.get("status");
  const status =
    statusParam && ORDER_STATUSES.includes(statusParam as OrderStatus)
      ? (statusParam as OrderStatus)
      : undefined;

  const orders = await listOrders({
    status,
    customer: searchParams.get("customer") ?? undefined,
    dateFrom: searchParams.get("dateFrom") ?? undefined,
    dateTo: searchParams.get("dateTo") ?? undefined,
  });

  return NextResponse.json(orders);
}

export async function POST(request: NextRequest) {
  let body: CreateOrderInput;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body" }, { status: 400 });
  }

  const error = validateCreateInput(body);
  if (error) {
    return NextResponse.json({ error }, { status: 400 });
  }

  const order = await createOrder(body);
  return NextResponse.json(order, { status: 201 });
}

function validateCreateInput(body: CreateOrderInput): string | null {
  if (!body.customerName?.trim()) return "Customer name is required";
  if (!body.customerEmail?.trim()) return "Email is required";
  if (!body.shippingAddress?.trim()) return "Shipping address is required";
  if (!body.sku?.trim()) return "SKU is required";
  if (!body.shippingMethod?.trim()) return "Shipping method is required";
  if (!Number.isFinite(body.quantity) || body.quantity < 1) {
    return "Quantity must be at least 1";
  }
  if (!Number.isFinite(body.unitPrice) || body.unitPrice < 0) {
    return "Price must be zero or greater";
  }
  return null;
}
