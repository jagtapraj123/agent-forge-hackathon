import Link from "next/link";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Pipeline" },
  { href: "/agents", label: "Agents" },
];

export function Nav({ active }: { active: string }) {
  return (
    <header className="border-b border-border bg-panel/50 backdrop-blur-md sticky top-0 z-50">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4">
        <Link href="/" className="flex items-center gap-2">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent/20 text-accent font-bold text-sm">
            SP
          </span>
          <span className="font-semibold tracking-tight">ShadowPM</span>
        </Link>
        <nav className="flex gap-1">
          {links.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={cn(
                "rounded-lg px-3 py-1.5 text-sm transition-colors",
                active === l.href
                  ? "bg-accent/20 text-accent"
                  : "text-muted hover:text-foreground hover:bg-white/5"
              )}
            >
              {l.label}
            </Link>
          ))}
        </nav>
      </div>
    </header>
  );
}
