"use client";

import { useCallback, useEffect, useState } from "react";
import { TicketCard } from "@/components/ticket-card";
import { PIPELINE_STAGES, type TicketRow } from "@/lib/types";
import type { TicketStore } from "@/lib/tickets";

type RealtimeMsg = {
  type?: string;
  table?: string;
  record?: TicketRow;
  old_record?: TicketRow;
};

function groupByStage(tickets: TicketRow[]) {
  const map = new Map<string, TicketRow[]>();
  for (const s of PIPELINE_STAGES) map.set(s.key, []);
  map.set("failed", []);

  for (const t of tickets) {
    const key = t.status === "failed" ? "failed" : t.status;
    const bucket = map.get(key) ?? map.get("new")!;
    bucket.push(t);
  }
  return map;
}

export function PipelineBoard({
  initialTickets,
  store,
}: {
  initialTickets: TicketRow[];
  store: TicketStore;
}) {
  const [tickets, setTickets] = useState(initialTickets);
  const [live, setLive] = useState(false);

  const upsert = useCallback((row: TicketRow) => {
    setTickets((prev) => {
      const i = prev.findIndex((t) => t.id === row.id);
      if (i >= 0) {
        const next = [...prev];
        next[i] = row;
        return next;
      }
      return [row, ...prev];
    });
  }, []);

  useEffect(() => {
    setTickets(initialTickets);
  }, [initialTickets]);

  useEffect(() => {
    if (store === "memory") {
      setLive(true);
      const poll = async () => {
        try {
          const res = await fetch("/api/tickets");
          const data = await res.json();
          if (Array.isArray(data.tickets)) {
            setTickets(data.tickets);
          }
        } catch {
          setLive(false);
        }
      };
      poll();
      const id = setInterval(poll, 3000);
      return () => clearInterval(id);
    }

    let ws: WebSocket | null = null;
    let cancelled = false;

    (async () => {
      const res = await fetch("/api/realtime-config");
      const cfg = await res.json();
      if (cancelled || !cfg.enabled) return;

      const base = (cfg.endpoint as string).replace(/^http/, "ws").replace(/\/$/, "");
      const url = `${base}/v1/${cfg.appId}/realtime?token=${encodeURIComponent(cfg.token)}`;
      ws = new WebSocket(url);

      ws.onopen = () => setLive(true);
      ws.onclose = () => setLive(false);
      ws.onerror = () => setLive(false);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data as string) as RealtimeMsg;
          if (msg.table !== "tickets") return;
          const row = msg.record ?? msg.old_record;
          if (row?.id) upsert(row);
        } catch {
          /* ignore */
        }
      };
    })();

    return () => {
      cancelled = true;
      ws?.close();
    };
  }, [store, upsert]);

  const grouped = groupByStage(tickets);
  const failed = grouped.get("failed") ?? [];

  const liveLabel =
    store === "memory"
      ? live
        ? "Live — polling local ticket store (3s)"
        : "Local store — waiting for tickets"
      : live
        ? "Live — Butterbase realtime"
        : "Static — configure Butterbase for live updates";

  return (
    <>
      <div className="mb-4 flex items-center gap-2 text-sm text-muted">
        <span
          className={`h-2 w-2 rounded-full ${live ? "bg-emerald-400 animate-pulse" : "bg-slate-500"}`}
        />
        {liveLabel}
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3 lg:grid-cols-5">
        {PIPELINE_STAGES.map((stage) => {
          const items = grouped.get(stage.key) ?? [];
          return (
            <section key={stage.key} className="flex flex-col gap-2 min-h-[200px]">
              <header className="flex items-center justify-between px-1">
                <h2 className="text-sm font-medium text-muted">{stage.label}</h2>
                <span className="text-xs text-muted/70">{items.length}</span>
              </header>
              <div className="flex flex-col gap-2 rounded-lg border border-dashed border-border/60 bg-surface/40 p-2 flex-1">
                {items.length === 0 ? (
                  <p className="text-xs text-muted/50 text-center py-8">No tickets</p>
                ) : (
                  items.map((t) => <TicketCard key={t.id} ticket={t} />)
                )}
              </div>
            </section>
          );
        })}
      </div>

      {failed.length > 0 && (
        <section className="mt-6">
          <header className="mb-2 flex items-center gap-2">
            <h2 className="text-sm font-medium text-red-400">Failed</h2>
            <span className="text-xs text-muted">{failed.length}</span>
          </header>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {failed.map((t) => (
              <TicketCard key={t.id} ticket={t} />
            ))}
          </div>
        </section>
      )}
    </>
  );
}
