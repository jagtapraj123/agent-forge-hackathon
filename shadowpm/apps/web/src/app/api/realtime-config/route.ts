import { NextResponse } from "next/server";

/** Butterbase is disabled; the dashboard polls the local ticket file instead. */
export async function GET() {
  return NextResponse.json({ enabled: false });
}
