# Icon, favicon and link preview

Every delivered app gets its own icon set and a link preview. When someone pastes the link into WhatsApp (or Telegram, Slack, LinkedIn, iMessage, Facebook), the chat shows a card with an image, a title and a short description. Those apps read the page's HTML **without running any JavaScript**, so everything below must be written into `index.html` itself. The title the engine sets at runtime is never seen by a link preview.

## What to produce

| Item | File | Size | Made by |
| --- | --- | --- | --- |
| Favicon (browser tab) | `icons/favicon.ico` | 16, 32, 48 | `scripts/make_icons.py` |
| PWA icons | `icons/icon-192.png`, `icons/icon-512.png`, `icons/maskable-512.png` | as named | `scripts/make_icons.py` |
| iPhone home-screen icon | `icons/apple-touch-icon.png` | 180 × 180 | `scripts/make_icons.py` |
| App name in the manifest | `manifest.webmanifest` | — | `scripts/make_icons.py --name --short` |
| **Share image** | `icons/share.png` | **1200 × 630**, PNG or JPG, **under 300 KB** | `scripts/make_icons.py --share` (or custom per spec below) |
| **Head tags** | `index.html` | — | you (template below) |

## The share image (1200 × 630)

It has to read at thumbnail size: WhatsApp shows it about 300 px wide, and sometimes as a small square crop from the centre. Design it in the engine's language, not as a poster:

* Paper background (`#F8F4EC`), one accent colour from `theme.accent`, the brass rule (`#C49A4A`) and the course icon letter, drawn the same way `make_icons.py` draws it.
* Left half: the icon tile (about 220 px) and below it the course code in Chivo Mono or a monospace fallback.
* Right half, large and short: the course title in Literata (60 to 72 px), one line of what it is ("Midterm revision · 1,083 questions · notes, figures and mock exams"), and the school or programme in small caps.
* Keep everything important inside the centre 630 × 630 square, so a square crop still shows the icon and the title.
* No screenshots of the app, no photos of people, no publisher logos or textbook covers.
* Save as PNG (or JPG if the PNG is over 300 KB). WhatsApp silently drops images that are too large or too slow to fetch.

Use Pillow with the bundled Literata (`assets/fonts/`). Reuse `make_icons.py`'s drawing code for the tile so the share image and the icon match. Look at the result at full size and at 300 px wide before delivering.

## Head tags for `index.html`

Replace the template's `<title>Revision</title>` and add the rest. `SITE` is the app's public https address, ending in `/`.

```html
<title>ECON101 Revision · Economics for Managers</title>
<meta name="description" content="Midterm revision for Economics for Managers: notes with figures, 1,083 practice questions with explanations, key ideas and mock exams.">
<meta name="application-name" content="ECON101 Revision">
<meta name="apple-mobile-web-app-title" content="ECON101">

<meta property="og:type" content="website">
<meta property="og:site_name" content="ECON101 Revision">
<meta property="og:title" content="ECON101 Revision · Economics for Managers">
<meta property="og:description" content="Notes, 1,083 practice questions with explanations, key ideas and mock exams. Works on your phone and offline.">
<meta property="og:url" content="SITE">
<meta property="og:image" content="SITEicons/share.png">
<meta property="og:image:secure_url" content="SITEicons/share.png">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="ECON101 Revision: Economics for Managers">

<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="ECON101 Revision · Economics for Managers">
<meta name="twitter:description" content="Notes, 1,083 practice questions with explanations, key ideas and mock exams.">
<meta name="twitter:image" content="SITEicons/share.png">

<link rel="icon" href="icons/favicon.ico" sizes="any">
<link rel="icon" href="icons/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
```

Rules:

* **`og:image` and `og:url` must be absolute https URLs.** A relative path works in a browser and fails in every chat app. If the hosting address is not known yet, ask for it; if the person can't say, leave `SITE` as a clearly marked placeholder and tell them it must be filled in before sharing.
* Title under about 60 characters, description under about 150. WhatsApp shows two lines of each. Put the course code and name first.
* Use real numbers from the build (question count, chapters) and update them on every rebuild.
* Keep `<meta name="robots" content="noindex">`. Link previews still work; search engines stay out.
* The image URL must be reachable without a login or a redirect.

## Checking it

1. Open the built `index.html` and confirm the tags are in the static HTML (view source, not the live DOM).
2. Confirm `icons/share.png` is 1200 × 630 and under 300 KB.
3. Once hosted: fetch the page with `curl -A "WhatsApp/2.23" SITE` and check the tags come back, then `curl -I SITEicons/share.png` and check for a `200` with an image content type.
4. Paste the link into a chat with yourself. WhatsApp caches a preview per URL, sometimes for days. To see a changed preview, share the link with a query string added (`SITE?v=2`).
5. Tell the person in the final report how the link will look and that existing chats keep the old preview.
