#!/usr/bin/env python3
"""Writes p/<id>/card.jpg for every puzzle in the app's book: the picture a shared puzzle link shows in a chat, a
post or a search result. Each card is that puzzle's own starting position, drawn the way the daily page draws its
board, with the puzzle's number and whose move it is.

    python3 tools/share_cards.py <path to the app's puzzles.json>           every puzzle
    python3 tools/share_cards.py <path to the app's puzzles.json> 12 40     only these

Run it when the app's book changes, before tools/puzzle_pages.py, which points each page at its card and stops if one
is missing. A card is 1200×630, the size link previews ask for. The drawing is a small page of its own, photographed
by Google Chrome without a window (set CHROME to use another copy) and saved as a JPEG by sips, so this runs on a Mac."""
import base64, concurrent.futures, json, os, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = os.environ.get("CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
N, WIDTH, HEIGHT = 7, 1200, 630
EMPTY, ORB, LIGHT, DARK = "0", "1", "2", "3"
TIDE = [(40, 1), (50, 2)]  # the same table as daily/puzzle.js: from these turns the shores are this much deeper

# The anchor the daily page draws on a tile (daily/puzzle.js).
ANCHOR = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
          'stroke-linejoin="round"><circle cx="12" cy="5.2" r="2"/><path d="M12 7.2V20M8.4 10.6h7.2M5 13a7 7 0 0 0 14 0"/></svg>')

# The colours and shapes are the daily page's (DAILY_STYLE in tools/puzzle_pages.py), at a fixed size.
CARD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  @font-face {{ font-family: "Fraunces"; font-weight: 500 600; src: url(data:font/woff2;base64,{font}) format("woff2"); }}
  * {{ box-sizing: border-box; }}
  html, body {{ margin: 0; width: {width}px; height: {height}px; overflow: hidden; }}
  body {{ background: radial-gradient(900px 620px at 78% 30%, #16345a 0, #102540 42%, #0b1a2b 100%); color: #eef3f8;
         font-family: -apple-system, "SF Pro Text", "Helvetica Neue", Helvetica, Arial, sans-serif; -webkit-font-smoothing: antialiased;
         display: flex; align-items: center; }}
  .grid {{ flex: none; margin-left: 58px; width: 514px; height: 514px; display: grid; grid-template-columns: repeat(7, 72px); grid-auto-rows: 72px; gap: 1px;
          background: rgba(255,255,255,.12); border: 2px solid rgba(255,255,255,.16); border-radius: 22px; overflow: hidden;
          box-shadow: 0 18px 50px rgba(0,0,0,.45); }}
  .cell {{ background: #0f2439; display: flex; align-items: center; justify-content: center; }}
  .cell.alt {{ background: #122840; }}
  .cell.shore-light {{ background: #cdbf97; }}
  .cell.shore-dark {{ background: #16181d; }}
  .orb {{ width: 58%; height: 58%; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #fff 0, #e9f8ff 38%, #a9d2e8 100%);
         box-shadow: 0 0 16px rgba(191,242,255,.7), 0 2px 4px rgba(0,0,0,.35); }}
  .tile {{ width: 66%; height: 66%; border-radius: 24%; display: flex; align-items: center; justify-content: center; box-shadow: 0 2px 5px rgba(0,0,0,.4); }}
  .tile svg {{ width: 64%; height: 64%; }}
  .light .tile {{ background: #dbd6c7; color: #4d4841; }}
  .dark .tile {{ background: #333847; color: #bfd9f2; border: 1px solid rgba(191,217,242,.28); }}
  .words {{ flex: 1; padding: 0 56px 0 60px; }}
  .brand {{ display: flex; align-items: center; gap: 16px; font: 600 38px/1 "Fraunces", Georgia, serif; }}
  .brand img {{ width: 60px; height: 60px; border-radius: 14px; }}
  h1 {{ font: 600 112px/1 "Fraunces", Georgia, serif; letter-spacing: -.015em; margin: 46px 0 22px; }}
  .sub {{ font: 500 40px/1.2 "Fraunces", Georgia, serif; color: #e4d6b2; margin: 0 0 26px; }}
  .brief {{ font-size: 27px; line-height: 1.4; color: #a7b6c6; margin: 0; }}
</style>
</head>
<body>
<div class="grid">{cells}</div>
<div class="words">
  <div class="brand"><img src="data:image/png;base64,{icon}" alt="">Swan Road</div>
  <h1>Puzzle {id}</h1>
  <p class="sub">Collect in {n} · {seat} to move</p>
  <p class="brief">Force a pearl onto {seat}’s shore within {moves}, whatever {other} does.</p>
</div>
</body>
</html>
"""


def tide_depth(turn):
    return max([depth for start, depth in TIDE if turn >= start], default=0)


def cells(puzzle):
    depth, out = tide_depth(puzzle["turn"]), []
    for r in range(N):
        for c in range(N):
            v = puzzle["cells"][r * N + c]
            kind = "shore-light" if r <= depth else "shore-dark" if r >= N - 1 - depth else "alt" if (r + c) % 2 == 0 else ""
            piece = ('<span class="orb"></span>' if v == ORB else f'<span class="tile">{ANCHOR}</span>' if v in (LIGHT, DARK) else "")
            side = " light" if v == LIGHT else " dark" if v == DARK else ""
            out.append(f'<div class="cell {kind}{side}">{piece}</div>')
    return "".join(out)


def card(puzzle, font, icon):
    seat = "Light" if puzzle["toMove"] == 0 else "Dark"
    return CARD.format(font=font, icon=icon, width=WIDTH, height=HEIGHT, cells=cells(puzzle), id=puzzle["id"], n=puzzle["n"],
                       seat=seat, other="Dark" if seat == "Light" else "Light",
                       moves="one move" if puzzle["n"] == 1 else f"{puzzle['n']} moves")


def shoot(puzzle, font, icon, work):
    """One card: the page, Chrome's picture of it, and the JPEG beside the puzzle's page."""
    page, shot = work / f"{puzzle['id']}.html", work / f"{puzzle['id']}.png"
    page.write_text(card(puzzle, font, icon), encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
                    "--force-device-scale-factor=1", f"--window-size={WIDTH},{HEIGHT}", f"--user-data-dir={work / ('profile-' + str(puzzle['id']))}",
                    "--virtual-time-budget=3000", f"--screenshot={shot}", page.as_uri()],
                   check=True, capture_output=True, timeout=180)
    out = ROOT / "p" / str(puzzle["id"]) / "card.jpg"
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "86", str(shot), "--out", str(out)], check=True, capture_output=True)
    size = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(out)], check=True, capture_output=True, text=True).stdout.split()
    assert size[-3] == str(WIDTH) and size[-1] == str(HEIGHT), (puzzle["id"], size)
    return puzzle["id"]


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if not pathlib.Path(CHROME).exists():
        sys.exit(f"share cards: no Chrome at {CHROME}; set CHROME to one")
    puzzles = json.load(open(sys.argv[1]))["puzzles"]
    only = {int(a) for a in sys.argv[2:]}
    if only:
        puzzles = [p for p in puzzles if p["id"] in only]
    font = base64.b64encode((ROOT / "assets/fonts/fraunces-latin.woff2").read_bytes()).decode()
    icon = base64.b64encode((ROOT / "assets/icon-180.png").read_bytes()).decode()
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(4) as pool:
        done = list(pool.map(lambda p: shoot(p, font, icon, pathlib.Path(tmp)), puzzles))
    print(f"share cards: {len(done)} written, {WIDTH}×{HEIGHT}")


if __name__ == "__main__":
    main()
