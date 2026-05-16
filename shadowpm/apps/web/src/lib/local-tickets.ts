import { readFile } from "fs/promises";
import type { TicketRow } from "./types";

import path from "path";

/** Same path as orchestrator: shadowpm/data/tickets.json */
function ticketsFilePath() {
  return path.join(process.cwd(), "../../data/tickets.json");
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
