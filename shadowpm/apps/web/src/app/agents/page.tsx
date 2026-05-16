import { Nav } from "@/components/nav";
import { Card } from "@/components/ui/card";

const AGENTFIELD_URL =
  process.env.NEXT_PUBLIC_AGENTFIELD_URL ?? "http://localhost:8080";

export default function AgentsPage() {
  return (
    <>
      <Nav active="/agents" />
      <main className="mx-auto max-w-5xl px-4 py-8 space-y-6">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Agent observability</h1>
          <p className="mt-1 text-sm text-muted">
            AgentField traces for triage, repro, patch, and deploy agents
          </p>
        </div>

        <Card className="overflow-hidden">
          <iframe
            title="AgentField"
            src={AGENTFIELD_URL}
            className="w-full min-h-[70vh] border-0 bg-surface"
          />
        </Card>

        <p className="text-xs text-muted">
          Set <code className="text-foreground/80">NEXT_PUBLIC_AGENTFIELD_URL</code> to your
          AgentField UI. When the orchestrator runs with AgentField enabled, spans appear here.
        </p>
      </main>
    </>
  );
}
