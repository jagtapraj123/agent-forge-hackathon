import { Nav } from "@/components/nav";
import { PipelineBoard } from "@/components/pipeline-board";
import { fetchTickets } from "@/lib/tickets";

export const dynamic = "force-dynamic";

export default async function HomePage() {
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
        </div>
        <PipelineBoard initialTickets={tickets} />
      </main>
    </>
  );
}
