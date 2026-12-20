# Hunterverse Dauntless site

Static site for the Dauntless 1.14.7 community server, built the same way as the Hunsterverse
MHF site (`EclipseKnight/hvmhfz.eclipseforge.xyz`), and wearing its theme: `css/styles.css` is the
Hunsterverse theme file copied whole, `css/dauntless.css` holds a few additions, and the shell,
page classes and changelog markup follow theirs.

Live URL (interim, while the hunsterverse.net record is pending):
`https://eclipseknight.github.io/dauntless-site/`. Future custom domain: `https://dauntless.hunsterverse.net`.
The server API stays at `https://dauntless.eclipseforge.xyz`, which is compiled into the game runtime.

## Status

Live on GitHub Pages: `https://eclipseknight.github.io/dauntless-site/` (built, links verified).
Pages: home, Play, Guides, Linux and Windows install guides, Rules, FAQ, Status, Changelog, Credits, 404.
The Play page is a Frontier-style path checklist (Windows, Linux / Steam Deck, already-have-the-game,
other versions) with installer slots, tick progress stored in localStorage `hunterverse.play`, reset
buttons, server-settings copy buttons and troubleshooting folds. The one-click setup files are
`HunterverseDauntlessSetup.exe` (NSIS wrapper around `install-hunterverse.ps1`) and
`install-hunterverse.sh`, plus the launcher AppImage, deb and Windows installer, all in the public
release `https://github.com/EclipseKnight/hunterverse-dauntless/releases/tag/v0.1.0` with SHA256SUMS.
The server status pill and the Status page read `https://dauntless.eclipseforge.xyz/launcher/v1/status`
and show online state, players in game and Ramsgate/Training Dojo readiness. Changelog last updated 20 December 2026. `dev/check-site.py` also validates in-page and cross-page `#fragment` anchors.

## Local preview

```
python3 dev/site-shell.py     # regenerate header/footer after editing dev/shell/
python3 dev/check-site.py     # must print "site shell OK" then "site checks OK"
python3 -m http.server 8130
```

Open `http://127.0.0.1:8130/`.

## Layout

```
index.html play.html guides.html status.html changelog.html credits.html 404.html
guides/install-linux.html guides/install-windows.html guides/rules.html guides/faq.html
css/styles.css          theme copied from the Hunsterverse site
css/dauntless.css       small additions (tile grid, status values, panel overrides, copy rows, Play checklists and buttons)
js/nav.js js/play.js js/status.js
assets/favicon.svg assets/brand/hunterverse-dauntless.svg
dev/shell/{nav.html,footer.html,pages.json}
dev/site-shell.py dev/check-site.py
bot/                    Discord bot (status/changelog posts + slash commands), see bot/README.md
```

## Rules

- **Never hand-edit the header or footer.** Edit `dev/shell/nav.html` / `footer.html` and run
  `python3 dev/site-shell.py`. Add new pages to `dev/shell/pages.json`. Links in the shell use
  `{{root}}` (filled as `../` per depth); links in pages are relative, never root-absolute.
- **Every new page** gets a shell marker pair, a `pages.json` row, a tile or link from somewhere,
  and a check run.
- **Changelog in the same push.** Every player-visible change gets a dated `<details class="cl-day">`
  entry with `<time class="cl-when" datetime="...Z">` stamps, newest first.
- **Bump `?v=N`** on `css/styles.css`, `js/nav.js`, `js/play.js`, `js/time.js` in every page when the
  file changes (the CDN caches them).
- **Theme:** do not edit `css/styles.css` by hand; it is a copy of the Hunsterverse theme. Put changes in
  `css/dauntless.css`. Re-copy the theme only when the upstream file changes.
- **Steps:** in this theme an `ol.steps` item needs its content in one wrapper (`<li><div>...</div></li>`);
  a bare `<strong>` plus text collapses the text into the number column.
- **Changelog markup:** month fold > day fold > topic section, `time.cl-when` per entry, topics listed
  under the day heading; same as the Hunsterverse changelog (see `docs/MHF-AUDIT.md` in the launcher repo).
- **No upstream artwork.** No Dauntless Forever or Mystic Paradox logos; text mark only.
- **Verify before pushing:** `python3 dev/check-site.py`, then cache-busted `curl` against the live
  page after the build finishes.

## Deploy

Live at `https://eclipseknight.github.io/dauntless-site/` (Pages, `main`, root). All internal links
are relative so the subpath works; the shell uses a `{{root}}` placeholder that `site-shell.py` fills
per page depth.

Custom domain later: add `CNAME` with `dauntless.hunsterverse.net`, set the custom domain in Pages,
then Cloudflare CNAME `dauntless` -> `eclipseknight.github.io` (proxy off for the first certificate).

The `.nojekyll` file must stay, or Pages builds with Jekyll.

Status pill and status page CORS: the backend answers `/launcher/v1/status` with
`Access-Control-Allow-Origin` for the configured allowed origins (`LAUNCHER_ALLOWED_ORIGINS`, currently
`https://eclipseknight.github.io` and the future custom domain), not a wildcard. Unknown origins get 403.
The response also carries `players`, `worlds` (`ramsgate`, `trainingDojo`, `ready`, `known`) and
`observedAt`. No player names are public.

Discord bot: `bot/` holds the gateway bot (`/status`, `/who`, `/connect`, `/changelog`, plus status
and changelog channel posts). It needs a Discord bot token and channel IDs; see `bot/README.md`.

## Open decisions

- Site hostname: `dauntless.hunsterverse.net` (proposed) or serve this site from the server VM at
  `dauntless.eclipseforge.xyz` root through Caddy.
- Server display name: working name "Hunterverse Dauntless".
- Registration policy, mod policy, rules page.

Plan and phases: `shattered-isles-launcher/docs/SITE.md`.
