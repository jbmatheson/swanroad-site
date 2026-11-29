#!/usr/bin/env python3
"""Tells search engines which pages changed, through IndexNow: one message reaches Bing and the other engines that
take part (Yandex, Seznam, Naver, Yep), and they fetch those pages soon after instead of waiting for their next
visit. Google does not take part; it reads sitemap.xml, which Search Console is given.

    python3 tools/indexnow.py <old commit> <new commit>   the pages that changed between two commits
    python3 tools/indexnow.py --all                       every page in sitemap.xml
    add --dry-run to print the list and send nothing

.github/workflows/indexnow.yml runs the first form after every push to main, once GitHub Pages serves the new
commit, so nobody runs this by hand. The key below is not a secret: IndexNow asks for it to be readable at
https://swanroad.app/<key>.txt, and that file sits in the root of this repository. Send only pages that changed;
an engine that is sent the whole site over and over stops listening."""
import json, pathlib, re, subprocess, sys, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HOST = "swanroad.app"
SITE = f"https://{HOST}/"
KEY = "eb72cbef0e98f3f483d8a505ed578816"
ENDPOINT = "https://api.indexnow.org/indexnow"
NO_COMMIT = re.compile(r"0*")


def everything():
    return re.findall(r"<loc>([^<]+)</loc>", (ROOT / "sitemap.xml").read_text())


def between(old, new):
    """The pages whose own file, or whose share picture, differs between two commits. A page that was removed is
    sent too: that is how an engine learns it is gone."""
    names = subprocess.run(["git", "diff", "--name-only", old, new], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    pages = set()
    for name in names:
        path = pathlib.PurePosixPath(name)
        if any(part.startswith(".") or part == "src" for part in path.parts[:-1]):
            continue
        if path.name == "index.html" or (path.name == "card.jpg" and path.parts[0] == "p"):
            folder = path.parent.as_posix()
            pages.add(SITE + ("" if folder == "." else folder + "/"))
    return sorted(pages)


def send(urls):
    body = json.dumps({"host": HOST, "key": KEY, "keyLocation": f"{SITE}{KEY}.txt", "urlList": urls}).encode()
    request = urllib.request.Request(ENDPOINT, data=body, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            return reply.status
    except urllib.error.HTTPError as error:
        sys.exit(f"indexnow: refused, HTTP {error.code} {error.read().decode(errors='replace')[:300]}")


def main():
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    assert (ROOT / f"{KEY}.txt").read_text().strip() == KEY, "the key file in the root does not hold the key"
    if args == ["--all"]:
        urls = everything()
    elif len(args) == 2:
        old, new = args
        if NO_COMMIT.fullmatch(old):  # a first push, or a run started by hand: nothing to compare with
            print("indexnow: no earlier commit to compare with, nothing sent (use --all to send every page)")
            return
        urls = between(old, new)
    else:
        sys.exit(__doc__)
    if not urls:
        print("indexnow: no page changed, nothing sent")
        return
    for url in urls:
        print("  " + url)
    if "--dry-run" in sys.argv:
        print(f"indexnow: {len(urls)} page(s) would be sent")
        return
    print(f"indexnow: {len(urls)} page(s) sent, HTTP {send(urls)}")


if __name__ == "__main__":
    main()
