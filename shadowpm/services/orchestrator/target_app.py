"""OrderFlow customer_app — paths and default URLs for ShadowPM agents."""

from __future__ import annotations

from pathlib import Path

# Monorepo root (agent-forge-hackathon/)
REPO_ROOT = Path(__file__).resolve().parents[3]
CUSTOMER_APP_DIR = REPO_ROOT / "customer_app"

DEFAULT_STAGING_URL = "http://localhost:3000"
DEFAULT_TARGET_REPO_URL = "https://github.com/jagtapraj123/agent-forge-hackathon"

# OrderFlow routes (no auth)
SALES_URL = f"{DEFAULT_STAGING_URL}/sales"
WAREHOUSE_URL = f"{DEFAULT_STAGING_URL}/warehouse"


def staging_url(path: str = "", *, base: str | None = None) -> str:
    root = (base or DEFAULT_STAGING_URL).rstrip("/")
    if not path:
        return root
    return f"{root}/{path.lstrip('/')}"


def customer_app_exists() -> bool:
    return CUSTOMER_APP_DIR.is_dir() and (CUSTOMER_APP_DIR / "package.json").exists()
