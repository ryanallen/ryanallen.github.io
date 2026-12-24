"""Has anyone said it before? Searches the old Voynich mailing list (1991 on, sources/voynich-nu/hist/list, and for December 2001 to 2005
the list's own archive, sources/voynich-net/Arch) and the Voynich Ninja forum at once.

    python voynich/tools/who-first.py "words near" "each other" [--gap 200] [--list] [--forum] [--show 12] [--wide 220]

Every pattern is a regular expression, and all must stand within --gap letters of each other. Oldest first, quoted lines left out.
"""
import argparse, email, email.policy, html, pathlib, re, sqlite3, sys
from email.utils import parsedate_to_datetime
ROOT = pathlib.Path(__file__).resolve().parents[1]
LIST = ROOT / "sources/voynich-nu/hist/list"
NET = ROOT / "sources/voynich-net/Arch"
FORUM = ROOT / "sources/voynich-ninja/forum.sqlite"


def near(body, pats, gap):
    for m in re.finditer(pats[0], body, re.I):
        a, b = max(0, m.start() - gap), m.end() + gap
        if all(re.search(p, body[a:b], re.I) for p in pats[1:]):
            return m.start()
    return None


def messages():
    for f in sorted(LIST.rglob("*.txt")):
        raw = f.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n")
        for part in re.split(r"(?m)(?:\A|\n)(?=From .*\d{4}\s*$)", raw):
            head, _, body = part.partition("\n\n")
            if "quoted-printable" in part:
                body = re.sub(r"=\n", "", body)
                body = re.sub(r"=([0-9A-F]{2})", lambda m: chr(int(m[1], 16)), body)
            g = lambda k: (re.search(rf"(?mi)^{k}:\s*(.*)", head) or [None, ""])[1].strip()
            yield f.name, g("Date"), g("From"), g("Subject"), re.sub(r"(?m)^\s*>.*$", "", body)
    for f in sorted(NET.rglob("msg*.html")):  # the list's own archive for the years voynich.nu lacks, one page a message
        raw = f.read_bytes().decode("utf-8", "replace").replace("\r\n", "\n")
        g = lambda k: html.unescape((re.search(rf"<!--X-{k}: (.*?) -->", raw) or [None, ""])[1])
        who = html.unescape(re.sub(r"<[^>]*>", "", (re.search(r"<li><em>From</em>: (.*?)</li>", raw, re.S) or [None, ""])[1]))
        body = (re.search(r"<!--X-Body-of-Message-->(.*?)<!--X-Body-of-Message-End-->", raw, re.S) or [None, ""])[1]
        body = html.unescape(re.sub(r"<[^>]*>", "", body))
        yield "voynich.net " + f.parent.parent.name + "/" + f.parent.name + "/" + f.name, g("Date"), who, g("Subject"), re.sub(r"(?m)^\s*(>|&gt;).*$", "", body)


def when(s):
    try:
        return parsedate_to_datetime(s).strftime("%Y-%m-%d")
    except Exception:
        y = re.search(r"\b(19|20)\d\d\b", s)
        return y[0] if y else "?"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("patterns", nargs="+")
    p.add_argument("--gap", type=int, default=200)
    p.add_argument("--list", action="store_true")
    p.add_argument("--forum", action="store_true")
    p.add_argument("--show", type=int, default=12)
    p.add_argument("--wide", type=int, default=220)
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    both = a.list == a.forum
    if a.list or both:
        hits = []
        for f, d, who, sub, body in messages():
            i = near(body, a.patterns, a.gap)
            if i is not None:
                hits.append((when(d), re.sub(r"\s*<[^>]*>|[\"']", "", who)[:28], f, sub[:50], re.sub(r"\s+", " ", body[max(0, i - a.wide):i + a.wide])))
        hits.sort()
        print(f"mailing list: {len(hits)} messages")
        for h in hits[:a.show]:
            print("  ", " | ".join(h))
    if a.forum or both:
        c = sqlite3.connect(FORUM)
        iso = lambda s: re.sub(r"(\d\d)-(\d\d)-(\d{4}).*", r"\3-\2-\1", s)
        hits = []
        for t, n, who, d, body in c.execute("select thread, number, author, posted, body from posts"):
            i = near(body or "", a.patterns, a.gap)
            if i is not None:
                hits.append((iso(d or ""), who, f"thread {t} #{n}", re.sub(r"\s+", " ", body[max(0, i - a.wide):i + a.wide])))
        hits.sort()
        print(f"forum: {len(hits)} posts")
        for h in hits[:a.show]:
            print("  ", " | ".join(h))


if __name__ == "__main__":
    main()
