"""Shared types for fetch strategies.

A `Strategy` enumerates candidate articles for one source. The runner takes
the candidates, inserts them into the DB (deduping by canonical_url), and
attaches topics. Each strategy can choose how to discover candidates:
RSS feed, archive index page, sitemap.xml, etc.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import date

import asyncpg
import httpx

from ..robots import RobotsCache


# Given candidate URLs, returns the subset already stored as articles.
# Supplied by the runner (backed by db.known_article_urls). Inserts use
# `on conflict (canonical_url) do nothing`, so fetching a page whose URL is
# already stored can never change the database: skipping it is equivalent.
KnownUrlLookup = Callable[[list[str]], Awaitable[set[str]]]


async def drop_known_urls(
    urls: list[str], known_urls: KnownUrlLookup | None
) -> tuple[list[str], int]:
    """Remove URLs already stored as articles. Returns (remaining, skipped)."""
    if known_urls is None or not urls:
        return urls, 0
    known = await known_urls(urls)
    remaining = [u for u in urls if u not in known]
    return remaining, len(urls) - len(remaining)


@dataclass(frozen=True)
class ArticleCandidate:
    """A discovered article — what the runner needs to insert one row.

    Most fields are optional because different discovery mechanisms expose
    different metadata. The runner gracefully handles missing fields.
    """

    title: str
    canonical_url: str
    author: str | None = None
    publication_date: date | None = None
    description: str | None = None
    og_image_url: str | None = None
    word_count: int | None = None
    reading_time_minutes: int | None = None
    access_tier: str = "unknown"  # free | metered | locked | unknown — see og.ACCESS_TIERS


@dataclass
class StrategyResult:
    """What a strategy returns to the runner after one fetch round."""

    status: str  # OK | NO_CHANGES | NO_RSS | BLOCKED | ERROR
    candidates: list[ArticleCandidate] = field(default_factory=list)
    http_status: int | None = None
    error_message: str | None = None
    # RSS-specific state that gets persisted on the source row so we can do
    # conditional GETs next time. Other strategies leave these None.
    etag: str | None = None
    last_modified: str | None = None


class Strategy(ABC):
    """Abstract base for fetch strategies."""

    @abstractmethod
    async def fetch(
        self,
        *,
        client: httpx.AsyncClient,
        source: asyncpg.Record,
        robots: RobotsCache,
        known_urls: KnownUrlLookup | None = None,
    ) -> StrategyResult:
        """Discover candidate articles for `source`.

        Implementations are responsible for respecting robots.txt
        (the RobotsCache helper handles this) and for not hammering
        the source (use `rate_limit.host_semaphore` for per-host concurrency).
        """
        raise NotImplementedError
