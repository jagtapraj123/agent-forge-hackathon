import { NextResponse } from "next/server";
import { fetchTickets, resolveTicketStore } from "@/lib/tickets";

/** Client polling endpoint for in-memory ticket store. */
export async function GET() {
  const store = resolveTicketStore();
  const tickets = await fetchTickets(100);
  return NextResponse.json({ store, tickets });
}
