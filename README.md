# Shattered Isles site

Static site for the Dauntless 1.14.7 community server, built the same way as the Hunsterverse
MHF site (`EclipseKnight/hvmhfz.eclipseforge.xyz`): plain HTML/CSS/JS, a generated shared shell,
checkers in `dev/`, and a changelog entry with every change.

Live URL (interim, while the hunsterverse.net record is pending):
`https://eclipseknight.github.io/dauntless-site/`. Future custom domain: `https://dauntless.hunsterverse.net`.
The server API stays at `https://dauntless.eclipseforge.xyz`, which is compiled into the game runtime.

## Status

Live on GitHub Pages: `https://eclipseknight.github.io/dauntless-site/` (built, links verified).
Pages: home, Play, Guides, Linux and Windows install guides, Changelog, Credits, 404.
Server status pill reads `https://dauntless.eclipseforge.xyz/launcher/v1/status` and shows offline until
the API is public.

## Local preview

```
python3 dev/site-shell.py     # regenerate header/footer after editing dev/shell/
python3 dev/check-site.py     # must print "site shell OK" then "site checks OK"
python3 -m http.server 8130
```

Open `http://127.0.0.1:8130/`.

## Layout

```
index.html play.html guides.html changelog.html credits.html 404.html
guides/install-linux.html guides/install-windows.html
css/styles.css
js/nav.js js/play.js js/time.js
assets/favicon.svg
dev/shell/{nav.html,footer.html,pages.json}
dev/site-shell.py dev/check-site.py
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

Status pill CORS: the backend response carries `Access-Control-Allow-Origin: *` (the status endpoint
is public). That is a Caddy `header_down` next to the reverse proxy for `dauntless.eclipseforge.xyz`;
see `shattered-isles-launcher/deploy/caddy/dauntless.caddyfile`.

## Open decisions

- Site hostname: `dauntless.hunsterverse.net` (proposed) or serve this site from the server VM at
  `dauntless.eclipseforge.xyz` root through Caddy.
- Server display name: working name "Shattered Isles".
- Registration policy, mod policy, rules page.

Plan and phases: `shattered-isles-launcher/docs/SITE.md`.
