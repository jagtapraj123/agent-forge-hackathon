import { NextResponse } from "next/server";
import { fetchTickets, resolveTicketStore } from "@/lib/tickets";

/** Client polling endpoint for the local ticket file. */
export async function GET() {
  const store = resolveTicketStore();
  const tickets = await fetchTickets(100);
  return NextResponse.json({ store, tickets });
}
