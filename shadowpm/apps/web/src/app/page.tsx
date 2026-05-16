import { Nav } from "@/components/nav";
import { PipelineBoard } from "@/components/pipeline-board";
import { butterbaseConfigured, fetchTickets } from "@/lib/butterbase";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const tickets = await fetchTickets(100);
  const configured = butterbaseConfigured();

  return (
    <>
      <Nav active="/" />
      <main className="mx-auto max-w-7xl px-4 py-8">
        <div className="mb-8">
          <h1 className="text-2xl font-semibold tracking-tight">Live pipeline</h1>
          <p className="mt-1 text-sm text-muted">
            Complaints flow from ingest → triage → repro → patch → deploy
          </p>
          {!configured && (
            <p className="mt-3 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-sm text-amber-200">
              Set BUTTERBASE_PROJECT_ID and BUTTERBASE_API_KEY in{" "}
              <code className="text-xs">shadowpm/.env</code> (copy to apps/web/.env.local)
              to load tickets.
            </p>
          )}
        </div>
        <PipelineBoard initialTickets={tickets} />
      </main>
    </>
  );
}
