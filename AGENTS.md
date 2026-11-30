# Name

The game is **Swan Road**: two words, no apostrophe, no extra s. That holds everywhere: pages, the devlog, the press kit, commit messages, file names and links. `.githooks/name-check` blocks any other form on commit and on push; a fresh clone needs `git config core.hooksPath .githooks` once.

# Footer

Every page ends with the same footer, and it lives in one place: `tools/footer.py`. Never edit a page's footer by
hand. Change it there, run `python3 tools/footer.py` (the pages kept by hand), then the two page tools
(`tools/puzzle_pages.py`, `tools/devlog.py`). `python3 tools/footer.py --check` fails if any page differs.

# Share pictures

Each numbered puzzle page has its own picture for link previews, `p/<id>/card.jpg`: that puzzle's starting position.
`tools/share_cards.py` draws them from the app's book (it needs Google Chrome and a Mac). When the book changes, run
it before `tools/puzzle_pages.py`, which stops if a card is missing.

# The puzzles page

`/puzzles/` shows all the puzzles as small drawings and links to every numbered page; each numbered page links to
its neighbours and back to it, and the footer links to it from every page. That is how a visitor and a search
engine reach the numbered pages, so keep those links. `tools/puzzle_pages.py` writes it with the rest. It is
`/puzzles/` and not `/p/` because a link under `/p/` opens the app on a phone that has it.

The list and the numbered pages draw a position with the same drawing (`picture()` in that tool), and a numbered
page's drawing says in words where every piece is. `tools/check_daily.py` reads the drawings back and compares them
with the board the daily page shares, so run it after changing either.

# The holiday page

`/holiday/` is the Holiday Daily Challenge, 2026-12-15 to 2027-01-04 (UTC days, as the app counts them): the daily
game on Split. It is kept by hand, like the home page; `tools/footer.py` and `tools/campaign.py` write its footer and
its App Store links (campaign name `holiday`, or the name in `?from=`, as on the daily page). Its picture,
`assets/holiday.jpg`, is the App Store event's own card, and `tools/holiday_card.py` makes the share picture from it.

The page's script says where things stand (starts in, day n of 21, ended), so the page itself needs no edit when the
challenge ends. The home page does: its two lines about the challenge carry `data-until="2027-01-05"` and stop
showing that day, and after it they, the `.season` rule and the script that hides them come out by hand.

# Search engines

- `tools/sitemap.py` writes `sitemap.xml` with the day each page last changed. Run it last, before the commit.
- After every push to main, `.github/workflows/indexnow.yml` waits until GitHub Pages serves the commit, then sends
  the pages that changed to Bing and the other IndexNow engines (`tools/indexnow.py`). The 32-character `.txt` file
  in the root is its public key. Do not remove it.
- Google reads the sitemap through Search Console, where the site was added on 2026-11-29. `googlefa749af1c7ff2f9e.html`
  in the root is the proof that the site is ours. Do not remove it.
- The home page says what the game is in an `application/ld+json` block, kept by hand; the numbered pages point at it.
  It quotes no rating until the App Store has one.
