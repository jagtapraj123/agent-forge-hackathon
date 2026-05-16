"""Slack → Ticket → ShadowPM pipeline."""

from __future__ import annotations

import asyncio
import logging
import os
import re
import sys
from pathlib import Path

from slack_bolt.async_app import AsyncApp
from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler
from slack_sdk.web.async_client import AsyncWebClient

_REPO = Path(__file__).resolve().parents[4]
_ORCH = _REPO / "shadowpm" / "services" / "orchestrator"
_SHARED = _REPO / "shadowpm" / "services" / "shared"
sys.path.insert(0, str(_ORCH))
sys.path.insert(0, str(_SHARED))

from memory import TicketMemory  # noqa: E402
from pipeline import run_pipeline  # noqa: E402
from schemas import Ticket  # noqa: E402

logger = logging.getLogger(__name__)

_SKIP_SUBTYPES = {"bot_message", "message_changed", "message_deleted"}


def create_app() -> AsyncApp:
    app = AsyncApp(token=os.environ["SLACK_BOT_TOKEN"])
    memory = TicketMemory()
    logger.info("Ticket store: %s", memory.backend)
    channel_allowlist = _parse_channels(os.environ.get("SLACK_CHANNEL_IDS", ""))

    @app.event("message")
    async def on_message(event, client: AsyncWebClient, context):
        channel = event.get("channel", "")
        text = (event.get("text") or "").strip()
        user = event.get("user", "unknown")
        subtype = event.get("subtype")

        logger.info(
            "[slack] message channel=%s user=%s subtype=%s len=%d text=%r",
            channel,
            user,
            subtype,
            len(text),
            text[:200] + ("…" if len(text) > 200 else ""),
        )

        if event.get("bot_id") or subtype in _SKIP_SUBTYPES:
            logger.info("[slack] skipped (bot or subtype=%s)", subtype or "bot")
            return

        if channel_allowlist and channel not in channel_allowlist:
            logger.info("[slack] skipped (channel not in allowlist)")
            return

        if len(text) < 10:
            logger.info("[slack] skipped (message too short, need >= 10 chars)")
            return

        thread_ts = event.get("thread_ts") or event.get("ts")

        logger.info(
            "[ingest] starting pipeline — user=%s channel=%s text=%r",
            user,
            channel,
            text,
        )

        ticket = Ticket(
            source="slack",
            raw_text=text,
            author_id=user,
            source_channel_id=channel,
            source_thread_id=thread_ts,
            source_message_id=event.get("ts"),
        )

        await client.chat_postMessage(
            channel=channel,
            thread_ts=thread_ts,
            text=f"ShadowPM received your report (`{ticket.id}`). Starting pipeline…",
        )

        async def notify(msg: str) -> None:
            await client.chat_postMessage(
                channel=channel,
                thread_ts=thread_ts,
                text=msg,
            )

        async def _run() -> None:
            try:
                logger.info("[pipeline] ticket_id=%s", ticket.id)
                result = await run_pipeline(ticket, memory, notify=notify)
                logger.info(
                    "[pipeline] done ticket_id=%s status=%s",
                    ticket.id,
                    result.status,
                )
                if result.status == "deployed":
                    await client.chat_postMessage(
                        channel=channel,
                        thread_ts=thread_ts,
                        text=(
                            f"✅ *Fix shipped* — try again: {result.deploy_url}\n"
                            f"PR: {result.patch.pr_url if result.patch else 'n/a'}"
                        ),
                    )
                elif result.status == "patched" and result.patch:
                    await client.chat_postMessage(
                        channel=channel,
                        thread_ts=thread_ts,
                        text=f"Patch ready (deploy pending): {result.patch.pr_url}",
                    )
                elif result.status == "failed":
                    await client.chat_postMessage(
                        channel=channel,
                        thread_ts=thread_ts,
                        text=f"❌ Pipeline stopped: {result.failure_reason or result.status}",
                    )
            except Exception as exc:
                logger.exception("pipeline failed")
                await client.chat_postMessage(
                    channel=channel,
                    thread_ts=thread_ts,
                    text=f"❌ ShadowPM error: {exc}",
                )

        asyncio.create_task(_run())

    return app


def _parse_channels(raw: str) -> set[str]:
    if not raw.strip():
        return set()
    return {c.strip() for c in re.split(r"[\s,]+", raw) if c.strip()}


async def start_socket_mode() -> None:
    app = create_app()
    handler = AsyncSocketModeHandler(app, os.environ["SLACK_APP_TOKEN"])
    await handler.start_async()


def _load_env() -> None:
    env_path = _REPO / "shadowpm" / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

    if not os.environ.get("SSL_CERT_FILE"):
        try:
            import certifi

            os.environ["SSL_CERT_FILE"] = certifi.where()
        except ImportError:
            pass


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    )
    _load_env()
    if not os.environ.get("SLACK_BOT_TOKEN") or not os.environ.get("SLACK_APP_TOKEN"):
        raise SystemExit("Set SLACK_BOT_TOKEN and SLACK_APP_TOKEN in shadowpm/.env")
    memory = TicketMemory()
    print(f"ShadowPM Slack bot — ticket store: {memory.backend}")
    print("Listening for messages ([ingest] logs complaints)…")
    asyncio.run(start_socket_mode())


if __name__ == "__main__":
    main()
