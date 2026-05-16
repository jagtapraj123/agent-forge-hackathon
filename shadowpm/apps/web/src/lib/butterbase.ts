import type { TicketRow } from "./types";

function cfg() {
  const appId = process.env.BUTTERBASE_PROJECT_ID;
  const apiKey = process.env.BUTTERBASE_API_KEY;
  const endpoint = (
    process.env.BUTTERBASE_ENDPOINT ?? "https://api.butterbase.ai"
  ).replace(/\/$/, "");
  return { appId, apiKey, endpoint, ok: Boolean(appId && apiKey) };
}

export function butterbaseConfigured() {
  return cfg().ok;
}

export async function fetchTickets(limit = 100): Promise<TicketRow[]> {
  const { appId, apiKey, endpoint, ok } = cfg();
  if (!ok) return [];

  const url = `${endpoint}/v1/${appId}/tickets?order=created_at.desc&limit=${limit}`;
  const res = await fetch(url, {
    headers: {
      Authorization: `Bearer ${apiKey}`,
      "Content-Type": "application/json",
    },
    next: { revalidate: 0 },
  });

  if (!res.ok) {
    console.error("Butterbase fetch tickets failed", res.status, await res.text());
    return [];
  }

  const data = await res.json();
  return Array.isArray(data) ? data : (data.data ?? []);
}

export async function fetchTicket(id: string): Promise<TicketRow | null> {
  const { appId, apiKey, endpoint, ok } = cfg();
  if (!ok) return null;

  const res = await fetch(`${endpoint}/v1/${appId}/tickets/${id}`, {
    headers: { Authorization: `Bearer ${apiKey}` },
    next: { revalidate: 0 },
  });

  if (!res.ok) return null;
  return res.json();
}

export async function getScreenshotUrl(objectId: string): Promise<string | null> {
  const { appId, apiKey, endpoint, ok } = cfg();
  if (!ok || objectId.startsWith("http")) return objectId.startsWith("http") ? objectId : null;

  const res = await fetch(`${endpoint}/storage/${appId}/download/${objectId}`, {
    headers: { Authorization: `Bearer ${apiKey}` },
    next: { revalidate: 3600 },
  });

  if (!res.ok) return null;
  const data = await res.json();
  return data.downloadUrl ?? null;
}
