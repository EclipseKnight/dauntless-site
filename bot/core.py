"""Pure helpers for the Hunterverse Dauntless Discord bot (no discord.py import)."""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_STATUS_URL = "https://dauntless.eclipseforge.xyz/launcher/v1/status"
DEFAULT_SITE_URL = "https://eclipseknight.github.io/dauntless-site/"
DEFAULT_STATE_FILE = "/var/lib/dauntless-bot/state.json"

USER_AGENT = "HunterverseDauntlessDiscordBot/1.0 (+https://eclipseknight.github.io/dauntless-site/)"


def fetch_json(url: str, timeout: float = 12.0) -> Any:
    req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


def fetch_text(url: str, timeout: float = 15.0) -> str:
    req = urllib.request.Request(url, headers={"accept": "text/html", "user-agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read().decode("utf-8", "replace")


def fetch_status(url: str = DEFAULT_STATUS_URL, timeout: float = 12.0) -> dict[str, Any]:
    raw = fetch_json(url, timeout=timeout)
    if not isinstance(raw, dict):
        raise ValueError("status endpoint returned a non-object")
    return raw


def status_view(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize the public status payload for commands and status embeds."""
    online = raw.get("online") is True
    worlds = raw.get("worlds") if isinstance(raw.get("worlds"), dict) else {}
    known = worlds.get("known") is not False
    ramsgate = bool(worlds.get("ramsgate")) if known else None
    dojo = bool(worlds.get("trainingDojo")) if known else None
    ready = int(worlds.get("ready") or 0) if known else None
    degraded = online and known and ready is not None and ready < 2
    state = "online" if online and not degraded else ("degraded" if online else "offline")
    players = raw.get("players")
    players = int(players) if isinstance(players, (int, float)) and not isinstance(players, bool) else None
    build = str(raw.get("supportedBuildChangelist") or "1.14.7")

    def world_word(value: bool | None) -> str:
        if value is None:
            return "unknown"
        return "up" if value else "down"

    if state == "online":
        headline = "Server online"
        summary = "Sign-in works and both hubs are ready (2/2)."
        color = "ok"
    elif state == "degraded":
        headline = "Server online, worlds degraded"
        summary = f"Sign-in works but only {ready}/2 hubs are ready."
        color = "warn"
    else:
        headline = "Server offline"
        summary = "Persistence is not healthy; sign-in and saving will fail until it recovers."
        color = "bad"

    return {
        "state": state,
        "color": color,
        "headline": headline,
        "summary": summary,
        "online": online,
        "players": players,
        "ramsgate": ramsgate,
        "ramsgate_word": world_word(ramsgate),
        "dojo": dojo,
        "dojo_word": world_word(dojo),
        "worlds_known": known,
        "worlds_ready": ready,
        "build": build,
        "observedAt": str(raw.get("observedAt") or ""),
    }


def transition_key(view: dict[str, Any]) -> str:
    """Status posts fire on availability changes, not on every player-count tick."""
    worlds = f"{view['ramsgate']}/{view['dojo']}" if view["worlds_known"] else "unknown"
    return f"{view['state']}|{worlds}|{view['build']}"


def transition_text(previous: str | None, current: dict[str, Any]) -> str:
    old = (previous or "").split("|")[0]
    if old == current["state"]:
        return ""
    if current["state"] == "online":
        return "The server is back online."
    if current["state"] == "degraded":
        return "The server is degraded: sign-in works but a hub is down."
    return "The server went offline."


ENTRY_RE = re.compile(r'<li>\s*<time class="cl-when" datetime="([^"]+)">([^<]+)</time>\s*(.*?)</li>', re.S)


def _strip_html(value: str) -> str:
    value = re.sub(r"<[^>]+>", "", value)
    return " ".join(html.unescape(value).split())


def parse_changelog_entries(page: str, limit: int = 8) -> list[dict[str, str]]:
    """Extract newest-first changelog entries from changelog.html."""
    entries: list[dict[str, str]] = []
    for match in ENTRY_RE.finditer(page):
        when_iso = match.group(1).strip()
        when_label = _strip_html(match.group(2))
        text = _strip_html(match.group(3))
        if not text:
            continue
        signature = hashlib.sha1(f"{when_iso}|{text}".encode("utf-8")).hexdigest()[:16]
        entries.append({"when": when_label, "datetime": when_iso, "text": text, "signature": signature})
    entries.sort(key=lambda item: item["datetime"], reverse=True)
    return entries[:limit]


def new_changelog_entries(entries: list[dict[str, str]], previous_signature: str | None) -> list[dict[str, str]]:
    """Entries newer than the last one announced; first run returns nothing (only records state)."""
    if not entries or not previous_signature:
        return []
    fresh: list[dict[str, str]] = []
    for entry in entries:
        if entry["signature"] == previous_signature:
            return fresh
        fresh.append(entry)
    # The old top entry vanished (page edited); announce the current top only.
    return [entries[0]] if entries[0]["signature"] != previous_signature else []


def load_state(path: str | os.PathLike[str] = DEFAULT_STATE_FILE) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_state(state: dict[str, Any], path: str | os.PathLike[str] = DEFAULT_STATE_FILE) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temp = target.with_suffix(target.suffix + ".tmp")
    temp.write_text(json.dumps(state, indent=2, sort_keys=True))
    temp.replace(target)


def format_observed(value: str) -> str:
    if not value:
        return "unknown"
    try:
        from datetime import datetime, timezone
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
        return parsed.strftime("%Y-%m-%d %H:%M:%S UTC")
    except ValueError:
        return value


def changelog_lines(entries: list[dict[str, str]], limit: int = 6) -> list[str]:
    lines: list[str] = []
    for entry in entries[:limit]:
        text = entry["text"]
        if len(text) > 260:
            text = text[:257].rstrip() + "..."
        lines.append(f"**{entry['when']}**: {text}")
    return lines
