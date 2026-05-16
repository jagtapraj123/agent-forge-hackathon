import type { OrderStatus } from "@/lib/types";
import { NextRequest, NextResponse } from "next/server";
import { getOrder, updateOrderStatus } from "@/lib/orders";
import { canTransition, ORDER_STATUSES } from "@/lib/statuses";

type RouteContext = { params: Promise<{ id: string }> };

export async function GET(_request: NextRequest, context: RouteContext) {
  const { id } = await context.params;
  const order = await getOrder(id);
  if (!order) {
    return NextResponse.json({ error: "Order not found" }, { status: 404 });
  }
  return NextResponse.json(order);
}

export async function PATCH(request: NextRequest, context: RouteContext) {
  const { id } = await context.params;
  const existing = await getOrder(id);
  if (!existing) {
    return NextResponse.json({ error: "Order not found" }, { status: 404 });
  }

  let body: { status?: string };
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON body" }, { status: 400 });
  }

  if (!body.status || !ORDER_STATUSES.includes(body.status as OrderStatus)) {
    return NextResponse.json({ error: "Valid status is required" }, { status: 400 });
  }

  const nextStatus = body.status as OrderStatus;
  if (!canTransition(existing.status, nextStatus)) {
    return NextResponse.json(
      {
        error: `Cannot move from ${existing.status} to ${nextStatus}. Only forward transitions are allowed.`,
      },
      { status: 400 },
    );
  }

  const order = await updateOrderStatus(id, nextStatus);
  return NextResponse.json(order);
}
