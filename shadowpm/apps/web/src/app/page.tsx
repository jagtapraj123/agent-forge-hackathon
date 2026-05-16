import { Nav } from "@/components/nav";
import { PipelineBoard } from "@/components/pipeline-board";
import { fetchTickets, resolveTicketStore } from "@/lib/tickets";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const store = resolveTicketStore();
  const tickets = await fetchTickets(100);

  return (
    <>
      <Nav active="/" />
      <main className="mx-auto max-w-7xl px-4 py-8">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold tracking-tight">Live pipeline</h1>
          <p className="mt-1 text-sm text-muted">
            Complaints flow from ingest → triage → repro → patch → deploy
          </p>
          {store === "memory" && (
            <p className="mt-3 rounded-lg border border-blue-500/40 bg-blue-500/10 px-3 py-2 text-sm text-blue-200">
              Using local ticket store (<code className="text-xs">shadowpm/data/tickets.json</code>
              ). Slack bot and dashboard share this file when Butterbase is not configured.
            </p>
          )}
          {store === "butterbase" && tickets.length === 0 && (
            <p className="mt-3 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-200">
              Connected to Butterbase — no tickets yet. File a bug via Slack to populate the
              board.
            </p>
          )}
        </div>
        <PipelineBoard initialTickets={tickets} store={store} />
      </main>
    </>
  );
}
