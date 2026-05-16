import { NextRequest, NextResponse } from "next/server";
import { getScreenshotUrl } from "@/lib/butterbase";

export async function GET(req: NextRequest) {
  const id = req.nextUrl.searchParams.get("id");
  if (!id) {
    return NextResponse.json({ error: "missing id" }, { status: 400 });
  }

  const url = await getScreenshotUrl(id);
  if (!url) {
    return NextResponse.json({ error: "not found" }, { status: 404 });
  }

  return NextResponse.json({ url });
}
