#!/usr/bin/env python3
"""Hunterverse Dauntless Discord bot: /status, /who, /connect, /changelog and status/changelog posts.

Environment (see .env.example): DISCORD_BOT_TOKEN, optionally DISCORD_STATUS_CHANNEL_ID,
DISCORD_CHANGELOG_CHANNEL_ID, DAUNTLESS_STATUS_URL, DAUNTLESS_SITE_URL, DAUNTLESS_STATE_FILE.
"""
from __future__ import annotations

import asyncio
import logging
import os
import sys
from pathlib import Path

import discord
from discord import app_commands
from discord.ext import commands, tasks

import core

log = logging.getLogger("dauntless-bot")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def load_dotenv(path: str | Path) -> None:
    try:
        lines = Path(path).read_text().splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_dotenv(Path(__file__).with_name(".env"))

TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
STATUS_CHANNEL_ID = os.environ.get("DISCORD_STATUS_CHANNEL_ID", "").strip()
CHANGELOG_CHANNEL_ID = os.environ.get("DISCORD_CHANGELOG_CHANNEL_ID", "").strip()
STATUS_URL = os.environ.get("DAUNTLESS_STATUS_URL", core.DEFAULT_STATUS_URL).strip()
SITE_URL = os.environ.get("DAUNTLESS_SITE_URL", core.DEFAULT_SITE_URL).strip().rstrip("/") + "/"
STATE_FILE = os.environ.get("DAUNTLESS_STATE_FILE", core.DEFAULT_STATE_FILE).strip()
POLL_SECONDS = max(30, int(os.environ.get("DAUNTLESS_POLL_SECONDS", "60") or "60"))

COLORS = {"ok": 0x58C48F, "warn": 0xE3A842, "bad": 0xE0604E, "gold": 0xB78A33}

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)
watch_task_started = False
tick_count = 0
state_lock = asyncio.Lock()


def channel_id(raw: str) -> int | None:
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


async def resolve_channel(raw: str):
    cid = channel_id(raw)
    if cid is None:
        return None
    channel = bot.get_channel(cid)
    if channel is not None:
        return channel
    try:
        return await bot.fetch_channel(cid)
    except Exception as exc:
        log.warning("cannot resolve channel %s: %s", cid, exc)
        return None


def status_embed(view: dict, title: str | None = None) -> discord.Embed:
    embed = discord.Embed(
        title=title or view["headline"],
        description=view["summary"],
        color=COLORS[view["color"]],
        url=SITE_URL + "status.html",
    )
    players = "unknown" if view["players"] is None else str(view["players"])
    embed.add_field(name="Players in game", value=players, inline=True)
    embed.add_field(name="Ramsgate", value=view["ramsgate_word"], inline=True)
    embed.add_field(name="Training Dojo", value=view["dojo_word"], inline=True)
    embed.add_field(name="Build", value=view["build"], inline=True)
    embed.add_field(name="Endpoint time", value=core.format_observed(view["observedAt"]), inline=False)
    embed.set_footer(text="Hunterverse Dauntless · dauntless.eclipseforge.xyz")
    return embed


def changelog_embed(entries: list[dict]) -> discord.Embed:
    lines = core.changelog_lines(entries, limit=6)
    embed = discord.Embed(
        title="Hunterverse Dauntless changelog",
        description="\n".join(lines) if lines else "No entries found.",
        color=COLORS["gold"],
        url=SITE_URL + "changelog.html",
    )
    embed.set_footer(text="Hunterverse Dauntless · full history on the site")
    return embed


@bot.tree.command(name="status", description="Show the Hunterverse Dauntless server status")
async def status_command(interaction: discord.Interaction) -> None:
    await interaction.response.defer()
    try:
        raw = await asyncio.to_thread(core.fetch_status, STATUS_URL)
        view = core.status_view(raw)
    except Exception as exc:
        log.warning("status command failed: %s", exc)
        await interaction.followup.send("Could not reach the status endpoint right now. Try again shortly or check " + SITE_URL + "status.html", ephemeral=True)
        return
    await interaction.followup.send(embed=status_embed(view))


@bot.tree.command(name="who", description="How many players are in game right now")
async def who_command(interaction: discord.Interaction) -> None:
    await interaction.response.defer(ephemeral=True)
    try:
        raw = await asyncio.to_thread(core.fetch_status, STATUS_URL)
        view = core.status_view(raw)
    except Exception as exc:
        log.warning("who command failed: %s", exc)
        await interaction.followup.send("Could not reach the status endpoint right now.", ephemeral=True)
        return
    players = "unknown" if view["players"] is None else str(view["players"])
    await interaction.followup.send(
        f"{players} player(s) in game. Ramsgate: {view['ramsgate_word']}, Training Dojo: {view['dojo_word']}. "
        f"Full status: {SITE_URL}status.html",
        ephemeral=True,
    )


@bot.tree.command(name="connect", description="Server address, ports and links")
async def connect_command(interaction: discord.Interaction) -> None:
    embed = discord.Embed(title="Connect to Hunterverse Dauntless", color=COLORS["gold"], url=SITE_URL + "play.html")
    embed.add_field(name="Server", value="`dauntless.eclipseforge.xyz`", inline=False)
    embed.add_field(name="Worlds", value="UDP `8780-8790`", inline=True)
    embed.add_field(name="Version", value="Dauntless `1.14.7` (build `647472`)", inline=True)
    embed.add_field(name="Launcher", value="**Hunsterverse Dauntless** · Server tab · Hunsterverse profile", inline=False)
    embed.add_field(name="Guides", value=f"[Install]({SITE_URL}guides.html) · [Rules]({SITE_URL}guides/rules.html) · [FAQ]({SITE_URL}guides/faq.html)", inline=False)
    embed.set_footer(text="Hunterverse Dauntless · community server, not affiliated with Phoenix Labs")
    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="changelog", description="Show the latest Hunterverse Dauntless changes")
async def changelog_command(interaction: discord.Interaction) -> None:
    await interaction.response.defer()
    try:
        page = await asyncio.to_thread(core.fetch_text, SITE_URL + "changelog.html")
        entries = core.parse_changelog_entries(page, limit=6)
    except Exception as exc:
        log.warning("changelog command failed: %s", exc)
        await interaction.followup.send("Could not load the changelog right now. Read it at " + SITE_URL + "changelog.html", ephemeral=True)
        return
    await interaction.followup.send(embed=changelog_embed(entries))


async def watch_tick() -> None:
    global tick_count
    tick_count += 1
    try:
        raw = await asyncio.to_thread(core.fetch_status, STATUS_URL)
        view = core.status_view(raw)
    except Exception as exc:
        log.warning("status poll failed: %s", exc)
        return
    key = core.transition_key(view)
    async with state_lock:
        state = core.load_state(STATE_FILE)
        previous = state.get("status") if isinstance(state.get("status"), str) else None
        changed = previous != key
        initial = previous is None
        if changed:
            state["status"] = key
            core.save_state(state, STATE_FILE)
    if changed and (not initial or STATUS_CHANNEL_ID):
        channel = await resolve_channel(STATUS_CHANNEL_ID)
        if channel is not None:
            note = core.transition_text(previous, view) if not initial else ""
            title = view["headline"]
            embed = status_embed(view, title=(title + (" · " + note if note else ""))[:256])
            try:
                await channel.send(embed=embed)
            except Exception as exc:
                log.warning("status post failed: %s", exc)
        elif STATUS_CHANNEL_ID:
            log.warning("status channel %s not found; status change not posted", STATUS_CHANNEL_ID)

    if tick_count == 1 or tick_count % 5 == 0:
        try:
            page = await asyncio.to_thread(core.fetch_text, SITE_URL + "changelog.html")
            entries = core.parse_changelog_entries(page, limit=8)
        except Exception as exc:
            log.warning("changelog poll failed: %s", exc)
            return
        if not entries:
            return
        async with state_lock:
            state = core.load_state(STATE_FILE)
            old_sig = state.get("changelog") if isinstance(state.get("changelog"), str) else None
            fresh = core.new_changelog_entries(entries, old_sig)
            if old_sig != entries[0]["signature"]:
                state["changelog"] = entries[0]["signature"]
                core.save_state(state, STATE_FILE)
        if fresh and CHANGELOG_CHANNEL_ID:
            channel = await resolve_channel(CHANGELOG_CHANNEL_ID)
            if channel is not None:
                try:
                    await channel.send(embed=changelog_embed(fresh))
                except Exception as exc:
                    log.warning("changelog post failed: %s", exc)


@tasks.loop(seconds=POLL_SECONDS)
async def watch_loop() -> None:
    try:
        await watch_tick()
    except Exception as exc:
        log.warning("watch tick failed: %s", exc)


@bot.event
async def on_ready() -> None:
    global watch_task_started
    log.info("signed in as %s", bot.user)
    try:
        synced = await bot.tree.sync()
        log.info("synced %d slash commands", len(synced))
    except Exception as exc:
        log.warning("slash command sync failed: %s", exc)
    if not watch_task_started:
        watch_task_started = True
        watch_loop.start()


def main() -> int:
    if not TOKEN:
        print("DISCORD_BOT_TOKEN is not set (copy .env.example to .env and fill it in).", file=sys.stderr)
        return 2
    if not STATUS_CHANNEL_ID:
        log.warning("DISCORD_STATUS_CHANNEL_ID is not set; automatic status posts are disabled")
    bot.run(TOKEN, log_handler=None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
