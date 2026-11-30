#!/usr/bin/env python3
"""Writes assets/holiday-social.jpg: the picture a link to /holiday/ shows in a chat, a post or a search result.
It is the holiday page's own picture (assets/holiday.jpg, the App Store event's card) with the event's name and
dates set on the sand below the board, where the App Store sets its own words on the same card.

    python3 tools/holiday_card.py

1200×630, the size link previews ask for. Like tools/share_cards.py, it is a small page photographed by Google Chrome
without a window (set CHROME to use another copy) and saved as a JPEG by sips, so this runs on a Mac."""
import base64, os, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = os.environ.get("CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
WIDTH, HEIGHT = 1200, 630
NAME, DATES = "Holiday Daily Challenge", "December 15 to January 4 · Swan Road"

# The picture is 16:9 and the card a little wider, so it is cut at the top, where there is only sky.
CARD = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<style>
  @font-face {{ font-family: "Fraunces"; font-weight: 500 600; src: url(data:font/woff2;base64,{font}) format("woff2"); }}
  html, body {{ margin: 0; width: {width}px; height: {height}px; overflow: hidden; }}
  body {{ background: #0b1a2b url(data:image/jpeg;base64,{art}) center bottom / cover no-repeat; -webkit-font-smoothing: antialiased; }}
  .words {{ position: absolute; left: 0; right: 0; bottom: 0; height: 172px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; color: #10233a; }}
  h1 {{ font: 600 58px/1 "Fraunces", Georgia, serif; letter-spacing: -.012em; margin: 0 0 12px; }}
  p {{ font: 500 29px/1 "Fraunces", Georgia, serif; margin: 0; color: #2c3f55; }}
</style>
</head>
<body><div class="words"><h1>{name}</h1><p>{dates}</p></div></body>
</html>
"""


def main():
    if not pathlib.Path(CHROME).exists():
        sys.exit(f"holiday card: no Chrome at {CHROME}; set CHROME to one")
    font = base64.b64encode((ROOT / "assets/fonts/fraunces-latin.woff2").read_bytes()).decode()
    art = base64.b64encode((ROOT / "assets/holiday.jpg").read_bytes()).decode()
    out = ROOT / "assets/holiday-social.jpg"
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        page, shot = work / "card.html", work / "card.png"
        page.write_text(CARD.format(font=font, art=art, width=WIDTH, height=HEIGHT, name=NAME, dates=DATES), encoding="utf-8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
                        "--force-device-scale-factor=1", f"--window-size={WIDTH},{HEIGHT}", f"--user-data-dir={work / 'profile'}",
                        "--virtual-time-budget=3000", f"--screenshot={shot}", page.as_uri()],
                       check=True, capture_output=True, timeout=180)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "86", str(shot), "--out", str(out)], check=True, capture_output=True)
    size = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(out)], check=True, capture_output=True, text=True).stdout.split()
    assert size[-3] == str(WIDTH) and size[-1] == str(HEIGHT), size
    print(f"holiday card: {out.relative_to(ROOT)}, {WIDTH}×{HEIGHT}")


if __name__ == "__main__":
    main()
