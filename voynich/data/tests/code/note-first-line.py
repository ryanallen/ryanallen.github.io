"""The first line of the note on the last page (f116v): every spelling given for its third and fourth words, looked up.

    python -X utf8 voynich/tools/note-first-line.py

For each spelling: is it a word in Köbler's dictionary of Middle High German, and in his dictionary of Middle Low German (sources/koebler,
searched by old-german.py), what the dictionary says it means, and who wrote that spelling within 400 letters of a word about the last page
on the Voynich Ninja forum or the mailing lists (the searches who-first.py does), oldest first. Writes meaning/note-first-line.tsv.
"""
import importlib, pathlib, re, sqlite3, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
G = importlib.import_module("old-german")
W = importlib.import_module("who-first")
ROOT = pathlib.Path(__file__).resolve().parents[1]
PAGE = r"116v|pox|leber|last page|marginalia|michiton"
# the word of the line, the spelling, the pattern that finds it in a message, the dictionary headword to look up when it differs
SPELLINGS = [
    ("third", "umen", r"\bumen\b", None), ("third", "umon", r"\bumon\b", None), ("third", "vinen", r"\b[vu]inen\b", None),
    ("third", "vinon", r"\b[vu]inon\b", None), ("third", "pinen", r"\bpinen\b", None), ("third", "vinnen (cysts in meat)", r"\b[vp]f?innen\b", "vinne"),
    ("third", "winen", r"\bwinen\b", None), ("third", "innen", r"\binnen\b", None),
    ("fourth", "putrifer", r"\bputrifer\b", None), ("fourth", "putriter", r"\bputriter\b", None), ("fourth", "pulfer (powder)", r"\bpul[fv]er\b", "pulfer"),
    ("fourth", "Lucifer, Lutzifer, putzifer", r"\b[lp]u(c|tz|z)ifer\b", None), ("fourth", "nutzifer", r"\bnutzifer\b", None),
    ("fourth", "kupfer, kutpfer (copper)", r"\bku(t?p)fer\b", "kupfer"),
    ("fourth", "purifier", r"\bpurifier\b", None),
    # searched alone, with no word about the page needed: Jacques Guy's 1993 message gives the letters far from any such word
    ("fourth", "?ntzifer, zifer (the letters, with no meaning or another one)", r"ntzifer|\bzifer\b", "unzifer"),
    ("fourth", "unzifer, untzifer, Ungeziefer (vermin)", r"\b[uv]n[tc]?zi[ef]+er\b|\bungezie?fer\b|\bvermin\b", "unzifer"),
]


def meaning(text):
    m, v = re.search(r"nhd\. ([^;]{0,90})", text), re.search(r"Vw\.: s\. ([^ ;,]+)", text)
    if m and not (v and v.start() < m.start()):
        return m[1].strip()
    m = v  # the entry only points to another spelling: follow it once
    if m:
        for _, _, t in G.look(m[1]):
            n = re.search(r"nhd\. ([^;]{0,90})", t)
            if n:
                return f"see {m[1]}: " + n[1].strip()
    return ""


def said(pat, alone=False):
    """Everyone who wrote the spelling near a word about the last page: (date, who, where), oldest first."""
    out = []
    for f, d, who, sub, body in W.messages():
        if W.near(body, [pat] if alone else [pat, PAGE], 400) is not None:
            out.append((W.when(d), re.sub(r"\s*<[^>]*>|[\"']", "", who)[:28].strip(), "list " + f))
    c = sqlite3.connect(W.FORUM)
    for thread, number, author, posted, body in c.execute("select thread, number, author, posted, body from posts"):
        if W.near(body, [pat] if alone else [pat, PAGE], 400) is not None:
            out.append((re.sub(r"(\d\d)-(\d\d)-(\d{4}).*", r"\3-\2-\1", posted), author, f"forum thread {thread} post {number}"))
    return sorted(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = [("word of the line", "spelling", "in the Middle High German dictionary", "what it means there", "in the Middle Low German dictionary",
             "messages that give this spelling near the last page", "first to write it", "when", "where")]
    for word, spell, pat, head in SPELLINGS:
        look = G.look(head or spell.split(",")[0].split(" ")[0])
        mhd = [t for _, l, t in look if l == "mhd"]
        mnd = [t for _, l, t in look if l == "mnd"]
        who = said(pat, spell.startswith("?"))
        first = who[0] if who else ("nobody found", "", "")
        rows.append((word, spell, "yes" if mhd else "no", meaning(mhd[0]) if mhd else "", "yes" if mnd else "no", len(who), first[1] if who else first[0], first[0] if who else "", first[2]))
        print(*rows[-1], sep=" | ")
    out = ROOT / "meaning/note-first-line.tsv"
    out.write_text("# written by tools/note-first-line.py\n" + "\n".join("\t".join(map(str, r)) for r in rows) + "\n", encoding="utf-8", newline="\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
