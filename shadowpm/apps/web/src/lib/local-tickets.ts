import { readFile } from "fs/promises";
import type { TicketRow } from "./types";

/** Same path as orchestrator: local ticket file in Downloads. */
function ticketsFilePath() {
  return "/Users/rajjagtap/Downloads/tickets.json";
}

export async function fetchLocalTickets(limit = 100): Promise<TicketRow[]> {
  try {
    const raw = await readFile(ticketsFilePath(), "utf-8");
    const data = JSON.parse(raw) as { tickets?: TicketRow[] };
    const rows = data.tickets ?? [];
    return rows.slice(0, limit);
  } catch {
    return [];
  }
}

export async function fetchLocalTicket(id: string): Promise<TicketRow | null> {
  const tickets = await fetchLocalTickets(500);
  return tickets.find((t) => t.id === id) ?? null;
}
