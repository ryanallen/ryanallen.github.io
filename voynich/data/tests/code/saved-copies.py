"""Is there a saved copy of every outside page the site links to? Looks each one up at the Internet Archive, and asks it to save the ones it lacks.

    python voynich/tools/saved-copies.py            look up links not looked up yet
    python voynich/tools/saved-copies.py --save     the same, then ask the Archive to save those with no copy
    python voynich/tools/saved-copies.py --list     links with no copy, and stop

Keeps evidence/saved-copies.tsv: address, the pages that link to it, the saved copy, the day it was saved, and what happened (saved, none, refused).
Only addresses go out, and none of our own. A link that opens a form or needs a sign-in is left out.
"""
import collections, concurrent.futures as cf, html, json, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT, HEAD = ROOT / "evidence/saved-copies.tsv", ("address", "pages", "copy", "day", "state")
SKIP = re.compile(r"ryanallen|/issues/new|docs\.google|drive\.google|//web\.archive\.org|\$\{|localhost")
AGENT = {"User-Agent": "Mozilla/5.0 (compatible; link-checker)"}


def links():
    g = collections.defaultdict(set)
    for f in sorted((ROOT / "web/site").glob("*.html")):
        for u in re.findall(r'href="(https?://[^"]+)"', f.read_text(encoding="utf-8")):
            u = html.unescape(u).split("#")[0]
            if not SKIP.search(u):
                g[u].add(f.name)
    return g


def get(u, wait=60):
    return urllib.request.urlopen(urllib.request.Request(u, headers=AGENT), timeout=wait)


def look(u):
    """The newest good copy: (address, day), None if there is none, False if the Archive didn't answer."""
    q = "https://web.archive.org/cdx/search/cdx?" + urllib.parse.urlencode({"url": u, "output": "json", "limit": "-1", "filter": "statuscode:200", "fl": "timestamp,original"})
    for go in range(4):
        try:
            r = json.loads(get(q).read())  # a blank reply is no answer, not "no copy"
            if len(r) > 1:
                return f"https://web.archive.org/web/{r[1][0]}/{r[1][1]}", r[1][0][:8]
            near = json.loads(get("https://archive.org/wayback/available?" + urllib.parse.urlencode({"url": u})).read())["archived_snapshots"].get("closest")
            return (near["url"].replace("http://web", "https://web", 1), near["timestamp"][:8]) if near and near["status"] == "200" else None
        except urllib.error.HTTPError as e:
            if e.code == 403:  # the owner asked the Archive not to show it
                return None
            time.sleep(15 * (go + 1))
        except (OSError, ValueError, KeyError):
            time.sleep(15 * (go + 1))
    return False


def save(u):
    try:
        at = get("https://web.archive.org/save/" + u, 180).geturl()
        q = re.search(r"/web/(\d{8})\d*/", at)
        return (at, q[1]) if q else None
    except urllib.error.HTTPError as e:
        return "wait" if e.code == 429 else None
    except OSError:
        return None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    have = {}
    if OUT.exists():
        for t in OUT.read_text(encoding="utf-8").splitlines()[2:]:
            q = dict(zip(HEAD, t.split("\t")))
            have[q["address"]] = q
    L = links()
    rows = {u: {**have.get(u, {"address": u, "copy": "", "day": "", "state": ""}), "pages": " ".join(sorted(p))} for u, p in L.items()}

    def write():
        OUT.write_text("# written by tools/saved-copies.py\n" + "\t".join(HEAD) + "\n" + "".join("\t".join(rows[u][h] for h in HEAD) + "\n" for u in sorted(rows)), encoding="utf-8", newline="\n")

    def put(u, r, no):
        rows[u].update(copy=r[0], day=r[1], state="saved") if r else rows[u].update(state=no)
    if "--list" not in sys.argv:
        new = [u for u in rows if not rows[u]["state"]]
        with cf.ThreadPoolExecutor(3) as ex:
            for i, (u, r) in enumerate(zip(new, ex.map(look, new))):
                if r is not False:
                    put(u, r, "none")
                if i % 20 == 0:
                    write()
        write()
    if "--save" in sys.argv:
        for u in [u for u in rows if rows[u]["state"] == "none"]:
            r = save(u)
            if r == "wait":
                time.sleep(90)
                r = save(u)
            if r != "wait":
                put(u, r, "refused")
            write()
            time.sleep(12)
    print(len(rows), "links:", dict(collections.Counter(r["state"] or "no answer" for r in rows.values())))
    for u, r in sorted(rows.items()):
        if r["state"] != "saved":
            print(r["state"] or "no answer", u)


if __name__ == "__main__":
    main()
