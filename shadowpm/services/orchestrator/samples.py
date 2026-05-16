"""Hardcoded sample complaints for triage verification (step 3)."""

from __future__ import annotations

from dataclasses import dataclass

from schemas import Ticket, TicketClassification, TicketSource


@dataclass(frozen=True)
class SampleComplaint:
    id: str
    source: TicketSource
    raw_text: str
    author_id: str
    expected: TicketClassification


SAMPLE_COMPLAINTS: list[SampleComplaint] = [
    SampleComplaint(
        id="s01",
        source="discord",
        raw_text=(
            "On the OrderFlow sales page, clicking Create order does nothing — "
            "no success message and the order never shows in the list."
        ),
        author_id="discord_user_101",
        expected="bug",
    ),
    SampleComplaint(
        id="s02",
        source="slack",
        raw_text=(
            "POST /api/orders returns 500 when I submit the create-order form on /sales. "
            "Happens every time after yesterday's deploy."
        ),
        author_id="U02CHECKOUT",
        expected="bug",
    ),
    SampleComplaint(
        id="s03",
        source="forum",
        raw_text=(
            "Feature request: please add a dark mode toggle in settings. "
            "Lots of us work late and the white UI is rough."
        ),
        author_id="forum_nightowl",
        expected="feature",
    ),
    SampleComplaint(
        id="s04",
        source="discord",
        raw_text="hey everyone, hope you're having a great weekend!! 🎉",
        author_id="discord_user_404",
        expected="noise",
    ),
    SampleComplaint(
        id="s05",
        source="slack",
        raw_text=(
            "The Save button on the project settings page does nothing when clicked. "
            "No network request in devtools. Reproduced 3/3 times."
        ),
        author_id="U02SAVEBUG",
        expected="bug",
    ),
    SampleComplaint(
        id="s06",
        source="forum",
        raw_text=(
            "Would love the ability to export reports to CSV for our finance team. "
            "Not urgent but would be a big win."
        ),
        author_id="forum_finops",
        expected="feature",
    ),
    SampleComplaint(
        id="s07",
        source="discord",
        raw_text="🔥🔥 Check out my crypto channel, 100x gains guaranteed discord.gg/scam",
        author_id="discord_spam_99",
        expected="noise",
    ),
    SampleComplaint(
        id="s08",
        source="slack",
        raw_text=(
            "User profile edits don't persist — I change my display name, see a success "
            "toast, refresh, and it's reverted. Blocking our rollout."
        ),
        author_id="U02PROFILE",
        expected="bug",
    ),
    SampleComplaint(
        id="s09",
        source="forum",
        raw_text="asdf jkl; qwerty",
        author_id="forum_bot_1",
        expected="noise",
    ),
    SampleComplaint(
        id="s10",
        source="slack",
        raw_text=(
            "Mobile web: the main nav overlaps the content on iPhone 15 — can't tap "
            "the Create button at all. Desktop works fine."
        ),
        author_id="U02MOBILE",
        expected="bug",
    ),
]


def sample_to_ticket(sample: SampleComplaint) -> Ticket:
    return Ticket(
        source=sample.source,
        raw_text=sample.raw_text,
        author_id=sample.author_id,
    )
