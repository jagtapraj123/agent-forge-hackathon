import Link from "next/link";

type Role = "home" | "sales" | "warehouse";

export function SiteHeader({ active }: { active: Role }) {
  return (
    <header className="site-header">
      <div className="site-header-inner">
        <Link href="/" className="logo">
          OrderFlow
        </Link>
        <nav className="nav-links">
          <Link
            href="/sales"
            className={`nav-link ${active === "sales" ? "active-sales" : ""}`}
          >
            Sales
          </Link>
          <Link
            href="/warehouse"
            className={`nav-link ${active === "warehouse" ? "active-warehouse" : ""}`}
          >
            Warehouse
          </Link>
        </nav>
      </div>
    </header>
  );
}
