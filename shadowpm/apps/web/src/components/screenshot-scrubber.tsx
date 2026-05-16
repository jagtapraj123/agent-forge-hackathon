"use client";

import { useState } from "react";
import Image from "next/image";

export function ScreenshotScrubber({ urls }: { urls: string[] }) {
  const [idx, setIdx] = useState(0);

  if (!urls.length) {
    return (
      <p className="text-sm text-muted py-8 text-center border border-dashed border-border rounded-lg">
        No screenshots captured
      </p>
    );
  }

  const current = urls[idx];

  return (
    <div className="space-y-3">
      <div className="relative aspect-video w-full overflow-hidden rounded-lg border border-border bg-black/40">
        <Image
          src={current}
          alt={`Repro screenshot ${idx + 1}`}
          fill
          className="object-contain"
          unoptimized
        />
      </div>
      <div className="flex items-center justify-between gap-2">
        <button
          type="button"
          disabled={idx === 0}
          onClick={() => setIdx((i) => Math.max(0, i - 1))}
          className="rounded-lg border border-border px-3 py-1 text-sm disabled:opacity-40 hover:bg-white/5"
        >
          Prev
        </button>
        <span className="text-xs text-muted">
          {idx + 1} / {urls.length}
        </span>
        <button
          type="button"
          disabled={idx >= urls.length - 1}
          onClick={() => setIdx((i) => Math.min(urls.length - 1, i + 1))}
          className="rounded-lg border border-border px-3 py-1 text-sm disabled:opacity-40 hover:bg-white/5"
        >
          Next
        </button>
      </div>
    </div>
  );
}
