import {
  butterbaseConfigured,
  fetchTicket as fetchButterbaseTicket,
  fetchTickets as fetchButterbaseTickets,
  getScreenshotUrl as getButterbaseScreenshotUrl,
} from "./butterbase";
import { fetchLocalTicket, fetchLocalTickets } from "./local-tickets";
import type { TicketRow } from "./types";

export type TicketStore = "butterbase" | "memory";

export function resolveTicketStore(): TicketStore {
  const forced = process.env.TICKET_STORE?.trim().toLowerCase();
  if (forced === "memory") return "memory";
  if (forced === "butterbase") return "butterbase";
  return butterbaseConfigured() ? "butterbase" : "memory";
}

export async function fetchTickets(limit = 100): Promise<TicketRow[]> {
  if (resolveTicketStore() === "butterbase") {
    return fetchButterbaseTickets(limit);
  }
  return fetchLocalTickets(limit);
}

export async function fetchTicket(id: string): Promise<TicketRow | null> {
  if (resolveTicketStore() === "butterbase") {
    return fetchButterbaseTicket(id);
  }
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
  if (resolveTicketStore() === "memory") {
    return null;
  }
  return getButterbaseScreenshotUrl(objectId);
}
