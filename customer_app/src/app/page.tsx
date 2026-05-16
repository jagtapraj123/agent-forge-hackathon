import Link from "next/link";
import { SiteHeader } from "@/components/SiteHeader";

export default function HomePage() {
  return (
    <>
      <SiteHeader active="home" />
      <main className="container">
        <h1 className="page-title">OrderFlow</h1>
        <p className="page-subtitle">
          Simple order management for your hackathon demo — no login required.
        </p>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
            gap: "1rem",
          }}
        >
          <Link href="/sales" className="card" style={{ display: "block" }}>
            <h2 style={{ margin: "0 0 0.5rem", color: "var(--sales-accent)" }}>
              Sales
            </h2>
            <p style={{ margin: 0, color: "var(--muted)" }}>
              Create new customer orders and track their status in the list.
            </p>
          </Link>
          <Link href="/warehouse" className="card" style={{ display: "block" }}>
            <h2
              style={{ margin: "0 0 0.5rem", color: "var(--warehouse-accent)" }}
            >
              Warehouse
            </h2>
            <p style={{ margin: 0, color: "var(--muted)" }}>
              Review incoming orders, filter the queue, and advance status forward.
            </p>
          </Link>
        </div>
      </main>
    </>
  );
}
