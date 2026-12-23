"""Hide a message in only some of the words of a fake, to see how small a message tools/hidden-letters.py can still find.

    python voynich/tools/hidden-part.py TEXTS OUT     TEXTS: a folder with the fakes, the coded books and keys.json; OUT: a new folder of the same kind

The filler is one of our fakes, which says nothing. The message is a coded book where each word stands for one letter. The message's words, in
order, take the places of some of the filler's words: 25, 50 or 75 percent of the words picked at random (the reader would need to know which
ones count), or every word on 25 or 50 percent of the pages. Filler words have the key "-". Only pages written the second way are used, the ones
the solver reads.
"""
import json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import texts_all as T

FILLERS, MESSAGE = ("my fake 2", "my fake 3"), "German letter alike"
LINE, WORD = re.compile(r"(<([^.>]+)\.[^>]*>\s*)(.*)"), re.compile(r"(<[^>]*>|[.])")


def words(path):
    """[(head, page, [parts])]; a part is a word or what stands between two."""
    out = []
    for t in path.read_text(encoding="utf-8").splitlines():
        q = LINE.match(t)
        if q:
            out.append((q[1], q[2], [x for x in WORD.split(q[3]) if x]))
    return out


def main():
    src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    dst.mkdir(parents=True, exist_ok=True)
    keys, new = json.loads((src / "keys.json").read_text(encoding="utf-8")), {}
    use = {p for p in T.DEV if T.CUR[p] == "B"}
    is_word = lambda x: not WORD.fullmatch(x)
    told, at = [], 0
    for _, page, parts in words(src / f"{MESSAGE}.txt"):
        for x in filter(is_word, parts):
            if page in use:
                told.append((x, keys[MESSAGE][at]))
            at += 1
    assert at == len(keys[MESSAGE])
    for filler in FILLERS:
        book = words(src / f"{filler}.txt")
        for how, share in (("words", .25), ("words", .5), ("words", .75), ("pages", .25), ("pages", .5)):
            r = random.Random(f"{filler}{how}{share}")
            pages = sorted({p for _, p, _ in book if p in use})
            picked = set(r.sample(pages, round(share * len(pages))))
            message, lines, key, n = iter(told), [], [], 0
            for head, page, parts in book:
                row = []
                for x in parts:
                    if is_word(x):
                        hide = page in use and (page in picked if how == "pages" else r.random() < share)
                        x, k = next(message, (x, "-")) if hide else (x, "-")
                        n += k != "-"
                        key.append(k)
                    row.append(x)
                lines.append(head + "".join(row))
            name = f"{filler}, message in {share:.0%} of the {how}"
            (dst / f"{name}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            new[name] = key
            print(name, "|", n, "letters hidden")
    (dst / "keys.json").write_text(json.dumps(new, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
