# Hunterverse Dauntless Discord bot

Discord bot for the Hunterverse Dauntless server. It provides slash commands and posts
availability changes and new changelog entries to channels you choose.

## Commands

- `/status`: live server state, players in game, Ramsgate and Training Dojo readiness, build and endpoint time.
- `/who`: short player-count and world summary (ephemeral).
- `/connect`: server host, UDP ports, version, launcher profile and guide links.
- `/changelog`: the latest entries parsed from the site's `changelog.html`.

## Automatic posts

- A status embed is posted to `DISCORD_STATUS_CHANNEL_ID` on the first run and whenever the
  server's availability state or world readiness changes. Player-count changes do not spam.
- New changelog entries are posted to `DISCORD_CHANGELOG_CHANNEL_ID` when the top of the site's
  changelog changes. The first run records the current top entry without posting.

## Setup

1. Create a Discord application and bot at the Developer Portal, enable the **Message Content**
   intent only if you need it (not required for slash commands), and invite it with the
   `applications.commands` and `bot` scopes plus permission to send messages and embeds.
2. Copy `.env.example` to `.env` and set `DISCORD_BOT_TOKEN`, `DISCORD_STATUS_CHANNEL_ID` and
   `DISCORD_CHANGELOG_CHANNEL_ID`. A `.env` is read at startup and is gitignored; keep it mode 600.
3. Install and run:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
chmod +x run.sh
./run.sh
```

The bot needs outbound HTTPS to `discord.com` and to `dauntless.eclipseforge.xyz` and the site.
State is kept in `DAUNTLESS_STATE_FILE` (default `/var/lib/dauntless-bot/state.json`), so a restart
does not repeat the last status or changelog post.

## Tests

```sh
python3 -m unittest -v test_core.py
python3 -m py_compile bot.py core.py
```

The tests cover status normalization (online, degraded, offline, unknown worlds), transition
keys, changelog parsing against the live `changelog.html` markup, new-entry detection and state
persistence. The gateway connection itself needs a real bot token.

## systemd

`deploy/dauntless-discord-bot.service` runs the bot from `/opt/dauntless-bot` as the `dauntless`
user. Create a dedicated system user, copy this directory to `/opt/dauntless-bot`, put `.env` in
mode 600, create `/var/lib/dauntless-bot`, then `systemctl enable --now dauntless-discord-bot`.

The bot is optional infrastructure: the server, launcher and site work without it. Slash commands
are synced globally on startup and may take a minute to appear in Discord the first time.
