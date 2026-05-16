import { NextResponse } from "next/server";

/** Server-only: exposes WS credentials to same-origin dashboard (hackathon internal). */
export async function GET() {
  const appId = process.env.BUTTERBASE_PROJECT_ID;
  const token = process.env.BUTTERBASE_API_KEY;
  const endpoint = process.env.BUTTERBASE_ENDPOINT ?? "https://api.butterbase.ai";

  if (!appId || !token) {
    return NextResponse.json({ enabled: false });
  }

  return NextResponse.json({
    enabled: true,
    appId,
    token,
    endpoint,
  });
}
