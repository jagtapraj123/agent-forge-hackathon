import { readFile } from "fs/promises";
import path from "path";
import { fetchLocalTicket, fetchLocalTickets } from "./local-tickets";
import type { TicketRow } from "./types";

export type TicketStore = "file";

export function resolveTicketStore(): TicketStore {
  return "file";
}

export async function fetchTickets(limit = 100): Promise<TicketRow[]> {
  return fetchLocalTickets(limit);
}

export async function fetchTicket(id: string): Promise<TicketRow | null> {
  return fetchLocalTicket(id);
}

export async function getScreenshotUrl(objectId: string): Promise<string | null> {
  if (
    objectId.startsWith("http://") ||
    objectId.startsWith("https://") ||
    objectId.startsWith("data:")
  ) {
    return objectId;
  }

  const screenshotPath = path.join(process.cwd(), "../../data", objectId);
  try {
    const bytes = await readFile(screenshotPath);
    return `data:image/png;base64,${bytes.toString("base64")}`;
  } catch {
    return null;
  }
}
