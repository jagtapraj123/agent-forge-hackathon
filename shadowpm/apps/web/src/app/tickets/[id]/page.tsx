import Link from "next/link";
import { notFound } from "next/navigation";
import { Nav } from "@/components/nav";
import { ScreenshotScrubber } from "@/components/screenshot-scrubber";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { PipelineProgress } from "@/components/ui/progress";
import { fetchTicket, getScreenshotUrl } from "@/lib/butterbase";
import { formatRelative } from "@/lib/utils";

export const dynamic = "force-dynamic";

async function resolveScreenshots(ids: string[]) {
  const urls: string[] = [];
  for (const id of ids) {
    const url = await getScreenshotUrl(id);
    if (url) urls.push(url);
  }
  return urls;
}

export default async function TicketPage({
  params,
}: {
  params: { id: string };
}) {
  const ticket = await fetchTicket(params.id);
  if (!ticket) notFound();

  const screenshotUrls = ticket.repro_artifact?.screenshots
    ? await resolveScreenshots(ticket.repro_artifact.screenshots)
    : [];

  return (
    <>
      <Nav active="/" />
      <main className="mx-auto max-w-4xl px-4 py-8 space-y-6">
        <Link href="/" className="text-sm text-muted hover:text-accent">
          ← Pipeline
        </Link>

        <header className="space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <Badge status={ticket.status}>{ticket.status}</Badge>
            <span className="text-xs text-muted uppercase">{ticket.source}</span>
            <span className="text-xs text-muted">· {formatRelative(ticket.updated_at)}</span>
          </div>
          <h1 className="text-xl font-semibold">Ticket {ticket.id.slice(0, 8)}…</h1>
          <PipelineProgress status={ticket.status} />
        </header>

        <Card className="p-4 space-y-2">
          <h2 className="text-sm font-medium text-muted">Complaint</h2>
          <p className="text-sm whitespace-pre-wrap">{ticket.raw_text}</p>
          {ticket.classification && (
            <p className="text-xs text-muted">
              Classification: <span className="text-foreground">{ticket.classification}</span>
            </p>
          )}
          {ticket.failure_reason && (
            <p className="text-xs text-red-400">Failure: {ticket.failure_reason}</p>
          )}
        </Card>

        {ticket.repro_plan && (
          <Card className="p-4 space-y-3">
            <h2 className="text-sm font-medium text-muted">Repro plan</h2>
            <p className="text-xs text-muted">
              Target: {ticket.repro_plan.target_url}
            </p>
            <ol className="list-decimal list-inside text-sm space-y-1">
              {ticket.repro_plan.steps.map((s, i) => (
                <li key={i}>
                  <span className="font-mono text-xs text-accent">{s.action}</span>
                  {s.selector && (
                    <span className="text-muted"> → {s.selector}</span>
                  )}
                  {s.value && <span className="text-muted"> = {s.value}</span>}
                </li>
              ))}
            </ol>
            <p className="text-xs text-muted">
              Expected: {ticket.repro_plan.expected_failure}
            </p>
          </Card>
        )}

        {ticket.repro_artifact && (
          <Card className="p-4 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-medium text-muted">Repro evidence</h2>
              <Badge status={ticket.repro_artifact.success ? "deployed" : "failed"}>
                {ticket.repro_artifact.success ? "success" : "failed"}
              </Badge>
            </div>
            <ScreenshotScrubber urls={screenshotUrls} />
            {ticket.repro_artifact.console_errors.length > 0 && (
              <div>
                <h3 className="text-xs font-medium text-muted mb-1">Console errors</h3>
                <pre className="text-xs bg-black/40 rounded-lg p-3 overflow-x-auto text-red-300">
                  {ticket.repro_artifact.console_errors.join("\n")}
                </pre>
              </div>
            )}
          </Card>
        )}

        {ticket.patch && (
          <Card className="p-4 space-y-3">
            <h2 className="text-sm font-medium text-muted">Patch / PR</h2>
            <a
              href={ticket.patch.pr_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm text-accent hover:underline break-all"
            >
              {ticket.patch.pr_url}
            </a>
            <p className="text-xs text-muted">
              Branch {ticket.patch.branch} · tests{" "}
              {ticket.patch.tests_passed ? "passed" : "failed"}
            </p>
            <p className="text-xs text-muted">
              Files: {ticket.patch.files_changed.join(", ")}
            </p>
            <pre className="text-xs bg-black/40 rounded-lg p-3 overflow-x-auto max-h-96">
              {ticket.patch.diff || "(no diff stored)"}
            </pre>
          </Card>
        )}

        {ticket.deploy_url && (
          <Card className="p-4 space-y-2">
            <h2 className="text-sm font-medium text-muted">Deploy</h2>
            <a
              href={ticket.deploy_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm text-emerald-400 hover:underline"
            >
              {ticket.deploy_url}
            </a>
            <p className="text-xs text-muted">
              Staging URL from deploy agent (Zeabur stub uses TARGET_STAGING_URL).
            </p>
          </Card>
        )}
      </main>
    </>
  );
}
