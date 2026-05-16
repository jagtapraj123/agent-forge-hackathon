export type TicketStatus =
  | "new"
  | "triaged"
  | "reproduced"
  | "patched"
  | "deployed"
  | "failed";

export type TicketSource = "discord" | "slack" | "forum";

export interface TicketRow {
  id: string;
  source: TicketSource;
  raw_text: string;
  author_id: string;
  source_channel_id?: string | null;
  source_thread_id?: string | null;
  source_message_id?: string | null;
  classification?: string | null;
  repro_plan?: ReproPlan | null;
  repro_artifact?: ReproArtifact | null;
  patch?: Patch | null;
  deploy_url?: string | null;
  status: TicketStatus;
  dedupe_similar_to?: string | null;
  repro_attempts?: number;
  failure_reason?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ActionStep {
  action: string;
  selector?: string;
  value?: string;
  url?: string;
}

export interface ReproPlan {
  target_url: string;
  steps: ActionStep[];
  expected_failure: string;
}

export interface ReproArtifact {
  success: boolean;
  screenshots: string[];
  console_errors: string[];
  network_failures: Record<string, unknown>[];
  failing_selector?: string | null;
}

export interface Patch {
  pr_url: string;
  branch: string;
  files_changed: string[];
  diff: string;
  tests_passed: boolean;
}

export const PIPELINE_STAGES: { key: TicketStatus; label: string }[] = [
  { key: "new", label: "New" },
  { key: "triaged", label: "Triaged" },
  { key: "reproduced", label: "Reproduced" },
  { key: "patched", label: "Patched" },
  { key: "deployed", label: "Deployed" },
];
