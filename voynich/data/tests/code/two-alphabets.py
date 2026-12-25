"""Has anyone pointed to Munich Cgm 351, or said why the note's last line switches alphabet? The searches, written down.

    python -X utf8 voynich/tools/two-alphabets.py        writes meaning/two-alphabets.tsv

Each row is one search of the Voynich Ninja forum and the two mailing-list archives (the searches who-first.py does): what was looked for,
what it had to stand near (within 400 letters), how many messages and posts have it, and the oldest. The last rows give the four words read
on the leaf, letter for letter, so the reading can be checked against the picture.
"""
import importlib, pathlib, re, sqlite3, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
W = importlib.import_module("who-first")
ROOT = pathlib.Path(__file__).resolve().parents[1]
SEARCHES = [
    ("the book’s shelf mark", r"cgm ?351\b", None),
    ("the spell’s first words", r"marbelstain|marmelstein ich|marble stone", None),
    ("a second alphabet inside a spell", r"secret alphabet|cipher alphabet|geheimschrift|secret script|mixed script|other alphabet", r"spell|charm|segen|zauber|incantation"),
    ("the note’s two Voynich words as hidden words", r"\b[ao]ror\b", r"hide|hidden|conceal|secret word|not to be read|taboo|name of the devil|devil"),
    ("devil’s names written in cipher", r"lucifer|teufel|teuffel|devil", r"in cipher|enciphered|cipher alphabet|secret alphabet|geheimschrift"),
]
READ = [("the word after “ich tritt dich”", "LVCIFER", "Lucifer"), ("before the next", "WIRSISTEN", "worst (most likely)"),
        ("before “drei”", "TEVFFEL", "devils"), ("after “in der”", "HELL", "hell")]


def said(pat, near):
    out = []
    pats = [pat] if near is None else [pat, near]
    for f, d, who, sub, body in W.messages():
        if W.near(body, pats, 400) is not None:
            out.append((W.when(d), re.sub(r"\s*<[^>]*>|[\"']", "", who)[:28].strip(), "list " + f))
    c = sqlite3.connect(W.FORUM)
    for thread, number, author, posted, body in c.execute("select thread, number, author, posted, body from posts"):
        if W.near(body, pats, 400) is not None:
            out.append((re.sub(r"(\d\d)-(\d\d)-(\d{4}).*", r"\3-\2-\1", posted), author, f"forum thread {thread} post {number}"))
    return sorted(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = [("what", "looked for", "had to stand near", "messages and posts found", "oldest", "who", "where")]
    for what, pat, near in SEARCHES:
        who = said(pat, near)
        rows.append((what, pat, near or "", len(who), who[0][0] if who else "", who[0][1] if who else "nobody", who[0][2] if who else ""))
        print(*rows[-1], sep=" | ")
    for where, word, means in READ:
        rows.append(("read on the leaf: " + where, word, "", "", "", means, "Munich, Cgm 351, f. 154"))
    (ROOT / "meaning/two-alphabets.tsv").write_text("# written by tools/two-alphabets.py\n" + "\n".join("\t".join(map(str, r)) for r in rows) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
