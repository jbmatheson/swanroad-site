#!/usr/bin/env python3
"""Writes p/<id>/index.html for every puzzle in the app's book, and daily/index.html: the pages a shared link lands on
for someone without the app. Also puzzles/index.html, which shows all of them: the page that links to every numbered
page, so a visitor and a search engine can reach them. usage: python3 tools/puzzle_pages.py <path to the app's puzzles.json>

The daily page plays today's puzzle in the browser, and only today's. daily/puzzle.js holds the rules and picks the
day's puzzle the way the app does, from the book this script writes into the page. So when the app's book changes,
run `python3 tools/share_cards.py <the same path>` (each numbered page's own picture for link previews), this again,
then `python3 tools/check_daily.py <path to swanroad-sim>` to prove the page still plays every puzzle the way the
simulator does, and `python3 tools/sitemap.py`. The numbered pages stay pictures: the archive is the app's."""
import html, json, pathlib, shlex, sys
import campaign, footer

ROOT = pathlib.Path(__file__).resolve().parent.parent
N = 7
TIDE = [(40, 1), (50, 2)]  # the same table as daily/puzzle.js: from these turns the shores are this much deeper

STORE = """<a class="btn" href="@HREF@"><svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M16.4 12.6c0-2.5 2-3.6 2.1-3.7-1.2-1.7-3-1.9-3.6-2-1.5-.2-3 .9-3.8.9-.8 0-2-.9-3.2-.9-1.7 0-3.2 1-4.1 2.5-1.8 3.1-.5 7.6 1.3 10.1.9 1.2 1.9 2.6 3.2 2.5 1.3-.1 1.8-.8 3.3-.8s2 .8 3.3.8c1.4 0 2.2-1.2 3.1-2.5 1-1.4 1.4-2.8 1.4-2.9-.1 0-2.9-1.1-3-4zM13.9 5.3c.7-.8 1.2-2 1-3.1-1 0-2.2.7-2.9 1.5-.6.7-1.2 1.9-1 3 1.1.1 2.2-.6 2.9-1.4z"/></svg>Get it on the App Store</a>"""

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page_title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="https://swanroad.app/{path}">
<meta property="og:type" content="website">
<meta property="og:title" content="{page_title}">
<meta property="og:description" content="{description}">
<meta property="og:image" content="https://swanroad.app/{image}">
{image_more}<meta property="og:url" content="https://swanroad.app/{path}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0b1a2b">
<meta name="apple-itunes-app" content="{banner}">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/icon-32.png">
<link rel="apple-touch-icon" href="/assets/icon-180.png">
<link rel="preload" href="/assets/fonts/fraunces-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/fonts/fraunces.css">
<style>
  :root {{ --bg: #0b1a2b; --ink: #eef3f8; --muted: #a7b6c6; --accent: #7fd4ea; --sand: #e4d6b2; --line: rgba(255,255,255,.08);
          --serif: "Fraunces", "Iowan Old Style", "Palatino", Georgia, serif; --sans: -apple-system, "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: var(--bg); color: var(--ink); font: 17px/1.6 var(--sans); -webkit-font-smoothing: antialiased; }}
  header.top {{ position: sticky; top: 0; backdrop-filter: blur(14px); background: rgba(11,26,43,.72); border-bottom: 1px solid var(--line); }}
  header.top .wrap {{ max-width: 1080px; margin: 0 auto; padding: 0 16px; display: flex; align-items: center; justify-content: space-between; height: 60px; }}
  .brand {{ display: flex; align-items: center; gap: 10px; color: var(--ink); text-decoration: none; font-family: var(--serif); font-size: 20px; font-weight: 600; }}
  .brand img {{ width: 32px; height: 32px; border-radius: 8px; }}
  nav a {{ color: var(--muted); text-decoration: none; margin-left: 20px; font-size: 15px; }}
  nav a:hover, nav a[aria-current] {{ color: var(--ink); }}
  @media (max-width: 640px) {{ nav a:not(:last-child):not(.cta) {{ display: none; }} }}
  @media (max-width: 380px) {{ nav a:not(.cta) {{ display: none; }} }}
  main {{ max-width: 680px; margin: 0 auto; padding: 48px 16px 72px; text-align: center; }}
  h1 {{ font-family: var(--serif); font-weight: 600; font-size: clamp(32px, 5vw, 44px); line-height: 1.1; margin: 0 0 6px; }}
  p {{ margin: 0 0 14px; }}
  .muted {{ color: var(--muted); }}
  a {{ color: var(--accent); }}
  .board {{ max-width: 420px; margin: 28px auto; }}
  .board svg {{ display: block; width: 100%; height: auto; border-radius: 14px; border: 1px solid rgba(255,255,255,.14); }}
  .btn {{ display: inline-flex; align-items: center; gap: 10px; margin: 18px 0 8px; padding: 14px 22px; border-radius: 14px; background: var(--accent); color: #0b1a2b; font-weight: 600; text-decoration: none; }}
  .btn svg {{ width: 22px; height: 22px; }}
{footer_css}
{style}</style>
{head}</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="/"><img src="/assets/icon-64.png" alt="" width="32" height="32">Swan Road</a><nav><a class="cta" href="/daily/"{current}>Daily puzzle</a><a href="/#how">How it plays</a><a href="/support/">Support</a><a href="/privacy/">Privacy</a></nav></div></header>
<main>
{main}</main>
{footer}
</body>
</html>
"""

# A numbered puzzle: the position as a picture, and the way to the app.
PUZZLE_MAIN = """  <h1>{title}</h1>
  <p class="muted">{subtitle}</p>
{board}
  <p>{brief}</p>
  {store}
  <p class="muted">With the app installed, this link opens the puzzle there.</p>
  <p class="muted">No iPhone to hand? <a href="/daily/">Play today’s puzzle in your browser</a>.</p>
  <p class="muted">{around}</p>
"""

# The shapes a drawing of a position is made of (picture(), below), written once into a page that shows any.
SHAPES = """  <svg width="0" height="0" style="position:absolute" aria-hidden="true" focusable="false"><defs>
    <pattern id="sea" width="20" height="20" patternUnits="userSpaceOnUse"><rect width="10" height="10" fill="#122840"/><rect x="10" y="10" width="10" height="10" fill="#122840"/></pattern>
    <pattern id="lines" width="10" height="10" patternUnits="userSpaceOnUse"><path d="M10 0V10H0" fill="none" stroke="#fff" stroke-opacity=".12" stroke-width=".3"/></pattern>
    <radialGradient id="orb" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#fff"/><stop offset=".45" stop-color="#e9f8ff"/><stop offset="1" stop-color="#a9d2e8"/></radialGradient>
    <g id="pearl"><circle cx="5" cy="5" r="3.7" fill="#bff2ff" opacity=".16"/><circle cx="5" cy="5" r="2.9" fill="url(#orb)"/></g>
    <g id="anchor" fill="none" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" transform="translate(2.9 2.9) scale(.175)"><circle cx="12" cy="5.2" r="2"/><path d="M12 7.2V20M8.4 10.6h7.2M5 13a7 7 0 0 0 14 0"/></g>
    <g id="light"><rect x="1.7" y="1.7" width="6.6" height="6.6" rx="1.6" fill="#dbd6c7"/><use href="#anchor" stroke="#4d4841"/></g>
    <g id="dark"><rect x="1.7" y="1.7" width="6.6" height="6.6" rx="1.6" fill="#333847" stroke="#bfd9f2" stroke-opacity=".28" stroke-width=".15"/><use href="#anchor" stroke="#bfd9f2"/></g>
  </defs></svg>"""

# All the puzzles on one page, as pictures of their starting positions, a length at a time. @SECTIONS@ is written below.
LIST_MAIN = """  <h1>The puzzles</h1>
  <p class="muted">Eighty positions, one to four moves deep</p>
  <p class="lead">In each one you force a pearl onto your shore within the moves given, whatever the other side does, and exactly one first move works. These are the starting positions. The puzzles are played in the app, where the first three of each length are free, and <a href="/daily/">today’s puzzle plays in your browser</a>.</p>
  @STORE@
@SHAPES@
@SECTIONS@"""

LIST_STYLE = """  main { max-width: 1080px; }
  h2 { font-family: var(--serif); font-weight: 600; font-size: 26px; line-height: 1.2; margin: 52px 0 18px; color: var(--sand); }
  .lead { max-width: 680px; margin: 18px auto 6px; }
  .puzzles { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 22px 18px; }
  .puzzles a { display: block; color: var(--ink); text-decoration: none; border-radius: 12px; }
  .puzzles a:focus-visible { outline: 3px solid #fff; outline-offset: 4px; }
  .puzzles a:hover .name { color: var(--accent); }
  .pos { display: block; width: 100%; height: auto; border-radius: 10px; border: 1px solid rgba(255,255,255,.14); }
  .name { display: block; margin-top: 8px; font-family: var(--serif); font-weight: 600; font-size: 18px; line-height: 1.3; }
  .who { display: block; color: var(--muted); font-size: 14px; line-height: 1.3; }
  @media (max-width: 420px) { .puzzles { grid-template-columns: repeat(2, 1fr); gap: 18px 12px; } }
"""

LIST_DESCRIPTION = "All eighty Swan Road puzzles as starting positions. Force a pearl onto your shore in one to four moves, whatever the other side does."
LENGTHS = {1: "One move", 2: "Two moves", 3: "Three moves", 4: "Four moves"}

# Today's puzzle, playable. Everything a search engine or a browser without scripts reads is written here; puzzle.js
# fills in the board and takes the fallback paragraph away.
DAILY_MAIN = """  <h1>Today’s Swan Road puzzle</h1>
  <p class="muted" id="sub">A free daily strategy puzzle, the same for everyone</p>
  <div id="game" hidden>
    <div class="bar" id="bar0"></div>
    <div class="grid" id="board" role="group" aria-label="The board: seven rows of seven squares. Light’s shore is the top row, Dark’s the bottom."></div>
    <div class="bar" id="bar1"></div>
    <p class="status" id="status" role="status"></p>
    <p class="sr" id="log" aria-live="polite"></p>
    <div class="controls" id="controls">
      <button type="button" class="ctl" id="reset">Reset</button>
      <button type="button" class="ctl" id="lift">Lift</button>
      <button type="button" class="ctl" id="cancel">Cancel</button>
      <button type="button" class="ctl go" id="confirm">Confirm</button>
    </div>
    <p class="muted small" id="stuck" hidden>Stuck? In the app this puzzle comes with a hint.</p>
    <div class="after" id="after" hidden>
      <p id="after-text">That was one position. In the app the other side fights back: four computer opponents, a friend across the table or online, and a daily game with a leaderboard. This puzzle is there every day too, with a hint when you want one and a streak to keep.</p>
      <button type="button" class="ctl" id="share">Share your result</button>
    </div>
  </div>
  <p id="fallback">Swan Road sets one puzzle a day, the same for everyone: force a pearl onto your shore in one to four moves, whatever the other side does. With scripts on, it plays right here.</p>
  @STORE@
  <p class="muted small">Free to download, no ads, no account. If you have the app, this link opens the puzzle there.</p>

  <section>
    <h2>How the puzzle works</h2>
    <ol class="rules">
      <li><strong>Your move.</strong> Place an anchor from your hand on any empty square, step one of your anchors to a square next to it, or lift one back into your hand.</li>
      <li><strong>Anchors pull.</strong> Every anchor pulls the pearls in its row and column: by 3 from the next square, 2 from two squares away, 1 from three. A pearl in between blocks the pull, and both sides’ anchors pull alike.</li>
      <li><strong>Pearls drift.</strong> After each move every pearl slides one square the way it is pulled hardest. Opposite pulls subtract, and when up-and-down equals left-and-right the pearl stays where it is.</li>
      <li><strong>Shores collect.</strong> A pearl that reaches a shore row is collected: Light’s shore is the top row, Dark’s the bottom. A pearl that slides onto an anchor sends that anchor back to its owner’s hand.</li>
    </ol>
    <p>The puzzle gives you one to four moves to force a pearl onto your shore, whatever the other side answers. Each puzzle has exactly one first move that works.</p>
    <p>The whole game runs on the same rules. <a href="/devlog/why-the-pearls-drift/">Why the pearls drift</a> sets them out, with the reasons for each.</p>
  </section>

  <section>
    <h2>Questions</h2>
    <h3>Is the daily puzzle free?</h3>
    <p>Yes. It plays in your browser with no account and no ads. The game itself is free on the App Store for iPhone and iPad; one optional purchase, Swan Road Complete, adds the 9×9 board, the full puzzle archive and more.</p>
    <h3>When does the puzzle change?</h3>
    <p>At midnight where you are. Everyone gets the same puzzle on the same day, here and in the app.</p>
    <h3>Can I play earlier puzzles?</h3>
    <p>In the app. Its archive holds eighty puzzles, from one move deep to four; the first three of each length are free and the rest come with Swan Road Complete. This page plays today’s puzzle only; <a href="/puzzles/">the puzzles page</a> shows every starting position.</p>
    <h3>What is Swan Road?</h3>
    <p><a href="/">Swan Road</a> is a two-player abstract strategy board game. Five pearls lie between two shores; anchors pull, pearls drift and the tide rises, and the first to pull three pearls home wins. Play the computer at four levels, a friend on one device or online, and a daily game with a leaderboard.</p>
    <h3>Does this page keep anything about me?</h3>
    <p>Your browser remembers which days you solved the puzzle, so the page can say so when you come back. Nothing is sent anywhere. On an iPhone or iPad the page plays three daily puzzles and then hands you to the app, where the daily puzzle is free.</p>
  </section>
  <script type="application/json" id="book">@BOOK@</script>
  <script src="/daily/puzzle.js" defer></script>
"""

DAILY_STYLE = """  header.top { z-index: 10; }
  h2 { font-family: var(--serif); font-weight: 600; font-size: 26px; line-height: 1.2; margin: 56px 0 14px; color: var(--sand); }
  h3 { font-size: 17px; font-weight: 600; margin: 22px 0 4px; }
  section { text-align: left; }
  section h2 { text-align: center; }
  .small { font-size: 15px; text-wrap: balance; }
  .sr { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  .rules { margin: 0 0 14px; padding-left: 22px; }
  .rules li { margin: 0 0 10px; }
  #game { max-width: 440px; margin: 26px auto 0; }
  .bar { display: flex; align-items: center; gap: 10px; padding: 8px 2px; font-size: 15px; color: var(--muted); }
  .bar .who { display: flex; align-items: center; gap: 8px; color: var(--ink); font-family: var(--serif); font-size: 18px; font-weight: 600; margin-right: auto; }
  .bar .chip { width: 24px; height: 24px; border-radius: 6px; display: inline-flex; align-items: center; justify-content: center; }
  .bar .chip svg { width: 16px; height: 16px; }
  .bar .you { font: 600 11px/1 var(--sans); letter-spacing: .04em; text-transform: uppercase; color: var(--accent); border: 1px solid var(--accent); border-radius: 6px; padding: 3px 6px; }
  .bar .pearls { display: inline-flex; gap: 5px; }
  .bar .pearls span { width: 14px; height: 14px; border-radius: 50%; border: 1.5px solid var(--muted); }
  .bar .pearls span.got { border-color: #dff6ff; background: radial-gradient(circle at 35% 30%, #fff, #bfeeff); }
  .grid { position: relative; display: grid; grid-template-columns: repeat(7, 1fr); gap: 1px; aspect-ratio: 1; background: rgba(255,255,255,.1);
          border: 1px solid rgba(255,255,255,.14); border-radius: 14px; overflow: hidden; touch-action: manipulation; }
  .cell { appearance: none; border: 0; padding: 0; margin: 0; border-radius: 0; cursor: pointer; background: #0f2439; color: inherit; font: inherit; -webkit-tap-highlight-color: transparent; }
  .cell.alt { background: #122840; }
  .cell.shore-light { background: #cdbf97; }
  .cell.shore-dark { background: #16181d; }
  .cell.selected { box-shadow: inset 0 0 0 3px var(--accent); }
  .cell.pending { box-shadow: inset 0 0 0 2px rgba(127,212,234,.55); }
  .cell.refused { box-shadow: inset 0 0 0 3px #ff8578; }
  .cell:focus-visible { outline: 3px solid #fff; outline-offset: -3px; position: relative; z-index: 3; }
  .grid.still .cell { cursor: default; }
  .pieces { position: absolute; inset: 0; pointer-events: none; z-index: 2; }
  .piece { position: absolute; left: 0; top: 0; width: calc(100% / 7); height: calc(100% / 7); display: flex; align-items: center; justify-content: center;
           transform: translate(calc(var(--c) * 100%), calc(var(--r) * 100%)); transition: transform .5s cubic-bezier(.3,.7,.3,1); }
  .piece > span { transition: opacity .28s ease, transform .28s ease; }
  .piece.gone > span { opacity: 0; transform: scale(.5); }
  .orb { width: 58%; height: 58%; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #fff 0, #e9f8ff 38%, #a9d2e8 100%); box-shadow: 0 0 14px rgba(191,242,255,.65), 0 2px 4px rgba(0,0,0,.35); }
  .tile { width: 66%; height: 66%; border-radius: 24%; display: flex; align-items: center; justify-content: center; box-shadow: 0 2px 5px rgba(0,0,0,.4); }
  .tile svg { width: 64%; height: 64%; }
  .light .tile, .chip.light { background: #dbd6c7; color: #4d4841; }
  .dark .tile, .chip.dark { background: #333847; color: #bfd9f2; border: 1px solid rgba(191,217,242,.28); }
  .ghost .tile { opacity: .6; outline: 2px dashed var(--accent); outline-offset: 2px; }
  .leaving .tile { opacity: .3; }
  .arriving .tile { animation: land .3s ease-out; }
  @keyframes land { from { transform: scale(.55); opacity: 0; } to { transform: none; opacity: 1; } }
  .grid.jolt { animation: jolt .28s linear; }
  @keyframes jolt { 18% { transform: translateX(10px); } 40% { transform: translateX(-8px); } 62% { transform: translateX(5px); } 84% { transform: translateX(-3px); } }
  .status { min-height: 3.2em; margin: 12px 0 10px; padding: 8px 12px; border-radius: 12px; display: flex; align-items: center; justify-content: center; }
  .status.wrong { color: #ff8578; background: rgba(255,133,120,.12); font-weight: 600; }
  .status.solved { color: var(--accent); background: rgba(127,212,234,.12); font-weight: 600; }
  .controls { display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }
  .ctl { appearance: none; border: 0; min-height: 46px; padding: 0 18px; border-radius: 12px; background: rgba(255,255,255,.09); color: var(--ink); font: 600 16px var(--sans); cursor: pointer; }
  .ctl.go { background: var(--accent); color: #0b1a2b; flex: 1 1 110px; }
  .ctl:disabled { opacity: .38; cursor: default; }
  .ctl:focus-visible, .btn:focus-visible { outline: 3px solid #fff; outline-offset: 2px; }
  .after { margin: 18px 0 0; padding: 16px 16px 14px; border: 1px solid var(--line); border-radius: 14px; background: rgba(255,255,255,.04); }
  .after p { margin: 0 0 12px; }
  [hidden] { display: none !important; }
  @media (prefers-reduced-motion: reduce) { .piece, .piece > span { transition: none; } .arriving .tile, .grid.jolt { animation: none; } }
"""

DAILY_DESCRIPTION = "Play today’s Swan Road puzzle free in your browser. Place an anchor, watch the pearls drift, and force one onto your shore. A new strategy puzzle every day."

# What search engines are told the page is. No rating appears here until the App Store has one to quote.
DAILY_DATA = {
    "@context": "https://schema.org",
    "@type": ["VideoGame", "WebApplication"],
    "name": "Swan Road daily puzzle",
    "url": "https://swanroad.app/daily/",
    "description": DAILY_DESCRIPTION,
    "image": "https://swanroad.app/assets/social.jpg",
    "genre": ["Puzzle", "Strategy", "Board game"],
    "gamePlatform": ["Web browser", "iOS"],
    "applicationCategory": "GameApplication",
    "operatingSystem": "Any",
    "inLanguage": "en",
    "isAccessibleForFree": True,
    "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
    "author": {"@type": "Organization", "name": "Mouse & Chisel Games", "url": "https://mouseandchisel.com"},
    "installUrl": "https://apps.apple.com/app/id6821428315",
}

def puzzle_data(number, title, description):
    """What search engines are told a numbered page is: a page of the site, about the game, with its own picture.
    The game's own facts are stated once, on the home page, and named here by their address."""
    return {
        "@context": "https://schema.org",
        "@type": "WebPage",
        "name": title,
        "url": f"https://swanroad.app/p/{number}/",
        "description": description,
        "inLanguage": "en",
        "primaryImageOfPage": {"@type": "ImageObject", "url": f"https://swanroad.app/p/{number}/card.jpg", "width": 1200, "height": 630},
        "isPartOf": {"@type": "WebSite", "@id": "https://swanroad.app/#site", "name": "Swan Road", "url": "https://swanroad.app/"},
        "about": {"@type": "VideoGame", "@id": "https://swanroad.app/#game", "name": "Swan Road", "url": "https://swanroad.app/"},
    }

def list_data(puzzles):
    """What search engines are told the list is: a page of the site that holds the numbered pages, in order."""
    return {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "The puzzles · Swan Road",
        "url": "https://swanroad.app/puzzles/",
        "description": LIST_DESCRIPTION,
        "inLanguage": "en",
        "isPartOf": {"@type": "WebSite", "@id": "https://swanroad.app/#site", "name": "Swan Road", "url": "https://swanroad.app/"},
        "about": {"@type": "VideoGame", "@id": "https://swanroad.app/#game", "name": "Swan Road", "url": "https://swanroad.app/"},
        "mainEntity": {"@type": "ItemList", "numberOfItems": len(puzzles), "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": f"Puzzle {p['id']}", "url": f"https://swanroad.app/p/{p['id']}/"} for i, p in enumerate(puzzles)]},
    }

def picture(cells, turn, label=None):
    """The position as a drawing, in the daily page's colours: late in a game the tide has risen and each shore is a
    row or two deeper. The shapes it uses are SHAPES. With a label it is a picture a screen reader reads; without
    one it is decoration beside words that already say what it is."""
    shore = 10 * (max([d for start, d in TIDE if turn >= start], default=0) + 1)
    said = f'role="img" aria-label="{html.escape(label)}"' if label else 'aria-hidden="true"'
    out = [f'<svg class="pos" viewBox="0 0 70 70" {said}><rect width="70" height="70" fill="#0f2439"/><rect width="70" height="70" fill="url(#sea)"/>'
           f'<rect width="70" height="{shore}" fill="#cdbf97"/><rect y="{70 - shore}" width="70" height="{shore}" fill="#16181d"/><rect width="70" height="70" fill="url(#lines)"/>']
    for i, v in enumerate(cells):
        if v in "123":
            out.append(f'<use href="#{ {"1": "pearl", "2": "light", "3": "dark"}[v] }" x="{i % N * 10}" y="{i // N * 10}"/>')
    return "".join(out) + "</svg>"

def embed(value):
    """JSON that is safe inside a script element."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

def columns(found):
    return f"column {found[0]}" if len(found) == 1 else "columns " + ", ".join(map(str, found[:-1])) + f" and {found[-1]}"

def described(cells, turn):
    """The position in words, a row at a time, for someone who cannot see the drawing."""
    depth = max([d for start, d in TIDE if turn >= start], default=0)
    shores = ("Light’s shore is the top row and Dark’s the bottom row." if depth == 0 else
              f"The tide has risen: Light’s shore is the top {('two', 'three')[depth - 1]} rows and Dark’s the bottom {('two', 'three')[depth - 1]}.")
    rows = []
    for r in range(N):
        kinds = []
        for value, one, many in (("1", "a pearl", "pearls"), ("2", "a Light anchor", "Light anchors"), ("3", "a Dark anchor", "Dark anchors")):
            found = [c + 1 for c in range(N) if cells[r * N + c] == value]
            if found:
                kinds.append(f"{one if len(found) == 1 else many} in {columns(found)}")
        if kinds:
            rows.append(f"Row {r + 1}: " + ", ".join(kinds) + ".")
    return (f"The starting position on the seven by seven board. {shores} " + " ".join(rows)
            + (" The other rows are empty." if len(rows) < N else ""))

def board(cells, turn):
    """A numbered page's picture of its puzzle."""
    return SHAPES + '\n  <div class="board">' + picture(cells, turn, described(cells, turn)) + "</div>"

def store_button(name):
    """The App Store button, carrying a campaign name (tools/campaign.py)."""
    return STORE.replace("@HREF@", campaign.href(name))

def write(path, link, name, **fields):
    out = ROOT / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    fields.setdefault("style", "")
    fields.setdefault("head", "")
    fields.setdefault("current", "")
    fields.setdefault("image", "assets/shot-puzzle.jpg")
    fields.setdefault("image_more", "")
    out.write_text(PAGE.format(path=path + "/", banner=campaign.banner(name, f"https://swanroad.app/{link}" if link else None),
                               footer_css=footer.CSS, footer=footer.HTML, **fields))

book = json.load(open(sys.argv[1]))
puzzles = book["puzzles"]
numbers = {p["id"] for p in puzzles}
missing = [p["id"] for p in puzzles if not (ROOT / "p" / str(p["id"]) / "card.jpg").exists()]
if missing:
    sys.exit(f"no share picture for puzzle(s) {missing}: run python3 tools/share_cards.py {shlex.quote(sys.argv[1])} first")
for p in puzzles:
    seat = "Light" if p["toMove"] == 0 else "Dark"
    other = "Dark" if seat == "Light" else "Light"
    moves = "one move" if p["n"] == 1 else f"{p['n']} moves"
    title = f"Puzzle {p['id']} · Swan Road"
    before, after = p["id"] - 1, p["id"] + 1
    around = " · ".join(([f'<a href="/p/{before}/">← Puzzle {before}</a>'] if before in numbers else [])
                        + ['<a href="/puzzles/">All the puzzles</a>']
                        + ([f'<a href="/p/{after}/">Puzzle {after} →</a>'] if after in numbers else []))
    description = f"Swan Road puzzle {p['id']}: force a pearl onto {seat}’s shore within {moves}, whatever {other} does."
    write(f"p/{p['id']}", f"p/{p['id']}", campaign.PUZZLE,
          page_title=title,
          description=description,
          image=f"p/{p['id']}/card.jpg",
          image_more=('<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
                      f'<meta property="og:image:alt" content="Puzzle {p['id']} of Swan Road: the starting position on the seven by seven board, {seat} to move.">\n'),
          head='<script type="application/ld+json">' + embed(puzzle_data(p["id"], title, description)) + "</script>\n",
          main=PUZZLE_MAIN.format(
              title=f"Puzzle {p['id']}",
              subtitle=f"Collect in {p['n']} · {seat} to move",
              board=board(p["cells"], p["turn"]),
              brief=f"{seat} to move. Force a pearl onto {seat}’s shore within {moves}, whatever {other} does. Anchors pull, pearls drift one square a turn toward the strongest pull, and a pearl that reaches a shore is collected.",
              store=store_button(campaign.PUZZLE),
              around=around))

# The list: a section for each length, shortest first, the puzzles in the book's order.
sections = ""
for n in sorted({p["n"] for p in puzzles}):
    sections += f'  <section>\n    <h2>{LENGTHS.get(n, f"{n} moves")}</h2>\n    <ul class="puzzles">\n'
    for p in puzzles:
        if p["n"] == n:
            seat = "Light" if p["toMove"] == 0 else "Dark"
            sections += (f'      <li><a href="/p/{p["id"]}/">{picture(p["cells"], p["turn"])}'
                         f'<span class="name">Puzzle {p["id"]}</span><span class="who">{seat} to move</span></a></li>\n')
    sections += "    </ul>\n  </section>\n"
write("puzzles", None, campaign.PUZZLE,
      page_title="Eighty strategy puzzles, one to four moves deep · Swan Road",
      description=LIST_DESCRIPTION,
      image="assets/social.jpg",
      style=LIST_STYLE,
      head='<script type="application/ld+json">' + embed(list_data(puzzles)) + "</script>\n",
      main=LIST_MAIN.replace("@STORE@", store_button(campaign.PUZZLE)).replace("@SHAPES@", SHAPES).replace("@SECTIONS@", sections))

# The page needs what the app's Puzzle type reads and no more, in the book's order: the day's puzzle is a position in it.
keep = ("id", "n", "toMove", "turn", "cells", "supply", "score", "tree")
web_book = {"version": book.get("version", 1), "puzzles": [{k: p[k] for k in keep} for p in puzzles]}
write("daily", "daily", campaign.DAILY,
      page_title="Daily strategy puzzle, free online · Swan Road",
      description=DAILY_DESCRIPTION,
      image="assets/social.jpg",
      current=' aria-current="page"',
      style=DAILY_STYLE,
      head='<script type="application/ld+json">' + embed(DAILY_DATA) + "</script>\n",
      main=DAILY_MAIN.replace("@STORE@", store_button(campaign.DAILY)).replace("@BOOK@", embed(web_book)))
print(f"wrote {len(puzzles)} puzzle pages, puzzles/ and daily/")
