"""Write every try behind the site's results, for evidence.html, where a reader can look at all of them.

    python voynich/tools/evidence.py FOLDER [NAME ...]     FOLDER as in texts_all.py; with names, only those tables

Tables go to web/site/data/tests/NAME.tsv, with column names a stranger can read, and the programs that made them to web/site/data/tests/code/.
The ways to pair sheets aren't saved: evidence.js works each one out from data/plant-lines.tsv and data/plant-greens.tsv, by its number.

  line-texts    the link between words, inside lines and across the line break, in every text with real lines
  all-texts     the same link inside lines in every text, with and without real lines
  first-words   first and third words of a line that are a known word with a letter in front, in every text with real lines
  q-words       every word found with and without q, and what the word before it ends in
  q-texts       the first letter that comes and goes most, in every text
  repeats       the phrases that come back with a small change
  repeats-random  the same search in each of the 20 random orders, with every phrase it found
  sheet-words   how many words each half of a plant sheet shares with each other half it could go with
  positions     where the green sits on the front and back of every leaf
  strokes       letters by the pen stroke they start with
  the rest      results already saved in meaning/, with columns renamed (SAVED)
"""
import collections, csv, importlib, pathlib, random, re, statistics as st, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import grid, texts_all as T
J = importlib.import_module("joins")
ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "web/site/data"
OUT = SITE / "tests"
F = sys.argv[1]
WAYS = {"Voynich (development pages)": "Voynich", "Voynich, Currier A": "Voynich, pages written the first way", "Voynich, Currier B": "Voynich, pages written the second way",
        "Voynich, all working pages": "Voynich", "Voynich, words shuffled within each page": "Voynich, words mixed up on each page",
        "Voynich, words shuffled across the text": "Voynich, words mixed up across the book"}
KIND = {"voynich": "Voynich", "language": "real language", "method": "code or computer fake", "made-up": "made up by a person", "broken": "Voynich, mixed up"}
CODE = dict(zip(("line-texts", "all-texts", "first-words", "q-words", "q-texts", "repeats", "repeats-random", "positions", "strokes"),
                ("evidence.py", "joins.py", "evidence.py", "evidence.py", "movable-letters.py", "near-repeats.py", "near-repeats.py", "evidence.py", "strokes.py")))


def rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def save(name, R):
    OUT.mkdir(parents=True, exist_ok=True)
    head = lambda k: re.sub(r"^Writer (\d): found, of what luck gives$", r"Scribe \1: times they wrote it, of the times it would come up with the words in random order", HEAD.get(k, k))
    R = [{head(k): v for k, v in q.items()} for q in R]
    with open(OUT / f"{name}.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(R[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(R)
    print(name, len(R), "rows")


def lined():
    """{text: (kind, pages)} for the texts whose lines are the scribe's or the poet's."""
    out = {"Voynich": ("Voynich", T.pages(T.copy("ZL"))), "Voynich, a second typed copy (Takahashi)": ("Voynich", T.pages(T.copy("IT")))}
    for k, p in T.rem(F).items():
        out[k[2:]] = ("medieval German poem" if k[0] == "V" else "medieval German, not a poem", p)
    verse = importlib.import_module("more-texts").tibetan()[1]
    out["Tibetan verse, five books"] = ("old Tibetan verse", verse)
    return out


def line_texts():
    R = []
    for name, (kind, P) in lined().items():
        r = random.Random(8)
        I = [(a[-1], b[0]) for p in P for l in p for a, b in zip(l, l[1:])]
        X = [(a[-1][-1], b[0][0]) for p in P for a, b in zip(p, p[1:]) if a and b]
        if min(len(I), len(X)) < 100:
            continue
        k = min(len(I), len(X))
        i, x = st.mean(J.tie(r.sample(I, k), r) for _ in range(5)), J.tie(X, r)
        R.append({"Text": name, "Kind": kind, "Line breaks counted": len(X), "Link inside a line": f"{i:.3f}", "Link across the line break": f"{x:.3f}",
                  "How much is left (%)": round(100 * x / i) if i > .02 else ""})
    R.sort(key=lambda q: (q["How much is left (%)"] == "", q["How much is left (%)"]))
    save("line-texts", R)
    for kind in sorted({q["Kind"] for q in R}):
        v = [q["How much is left (%)"] for q in R if q["Kind"] == kind and q["How much is left (%)"] != ""]
        print("   ", kind, len(v), "middle", st.median(v), "lowest", min(v), "highest", max(v))


def all_texts():
    save("all-texts", sorted(({"Text": WAYS.get(q["text"], q["text"]), "Kind": KIND[q["kind"]], "Pairs of words": q["pairs"], "Link inside a line": f"{float(q['inside']):.3f}"}
                              for q in rows(ROOT / "meaning/joins.tsv") if q["inside"]), key=lambda q: -float(q["Link inside a line"])))


def first_words():
    R = []
    for name, (kind, P) in lined().items():
        if "Tibetan" in name:
            continue
        whole = collections.Counter(w for p in P for l in p for w in l[1:])
        skip = kind == "Voynich"
        a = [l[0] for p in P for i, l in enumerate(p) if len(l) > 3 and (i or not skip) and len(l[0]) > 3]
        b = [l[2] for p in P for i, l in enumerate(p) if len(l) > 3 and (i or not skip) and len(l[2]) > 3]
        hit = [w for w in a if not whole[w] and whole[w[1:]] >= 2]
        R.append({"Text": name, "Kind": kind, "First words checked": len(a), "Known word with a letter in front (%)": f"{100 * len(hit) / len(a):.1f}",
                  "Third words, the same (%)": f"{100 * sum(whole[w] == 1 and whole[w[1:]] >= 2 for w in b) / len(b):.1f}", "Every first word it found": " ".join(hit)})
    save("first-words", sorted(R, key=lambda q: -float(q["Known word with a letter in front (%)"])))
    g = [float(q["Known word with a letter in front (%)"]) for q in R if "German" in q["Kind"]]
    print("    German", len(g), "middle", st.median(g), "highest", max(g), "Voynich", [q["Known word with a letter in front (%)"] for q in R if q["Kind"] == "Voynich"])


def q_words():
    import meaning as M
    P = [(a[-1], b) for p in M.texts()["Voynich (development pages)"][1] for l in p for a, b in zip(l, l[1:])]
    n = collections.Counter(b for _, b in P)
    both = sorted((w for w in n if n[w] >= 10 and n["q" + w] >= 10), key=lambda w: -n[w] - n["q" + w])
    R, tot = [], collections.defaultdict(lambda: [0, 0])
    for w in both:
        q = {"Word": w, "With q": "q" + w, "Times without q": n[w], "Times with q": n["q" + w]}
        rest = [0, 0]
        for e in "ylnr":
            y, a = sum(x == e and b == "q" + w for x, b in P), sum(x == e and b in (w, "q" + w) for x, b in P)
            tot[e][0] += y
            tot[e][1] += a
            if e != "y":
                rest = [rest[0] + y, rest[1] + a]
            q[f"After {e}: has q"] = f"{y} of {a}"
        up = q["After y: has q"].split(" of ")
        q["More often after y?"] = "yes" if int(up[0]) / max(1, int(up[1])) > rest[0] / max(1, rest[1]) else "no"
        R.append(q)
    save("q-words", R)
    print("   ", {e: f"{a / b:.0%} of {b}" for e, (a, b) in tot.items()}, collections.Counter(q["More often after y?"] for q in R))


def q_texts():
    save("q-texts", [{"Text": WAYS.get(q["text"], q["text"]), "Kind": KIND[q["kind"]], "Letter": q["letter"] or "none", "Words with and without it": q["word_pairs"],
                      "Places counted": q["places"], "How much the word before decides": f"{float(q['bits']):.3f}", "Highest by luck": f"{float(q['chance']):.3f}", "Some of the words": q["examples"]}
                     for q in rows(ROOT / "meaning/movable-letters.tsv")])


def show(a, b, d, al):
    return {"Place": a[1], "Words": " ".join(a[3]), "Other place": b[1], "Other words": " ".join(b[3]), "Letters changed": d}


def repeats():
    N = importlib.import_module("near-repeats")
    lines, meta = N.dev_lines()
    save("repeats", [show(*q) for q in sorted(N.find(lines), key=lambda q: q[2])])
    rng, R = random.Random(N.SEED), []
    for i in range(N.SHUFFLES):
        found = N.find(N.shuffled_lines(meta, rng))
        R += [{"Random order": i + 1, "Found in it": len(found), **show(*q)} for q in found] or [{"Random order": i + 1, "Found in it": 0}]
    save("repeats-random", [dict({k: "" for k in R[0]}, **q) if len(q) > 2 else {**{k: "" for k in max(R, key=len)}, **q} for q in R])
    c = [next(q["Found in it"] for q in R if q["Random order"] == i + 1) for i in range(N.SHUFFLES)]
    print("    each random order", c, "average", st.mean(c), "most", max(c))


def positions():
    P, R = {q["page"]: q for q in rows(SITE / "plant-position.tsv")}, []
    for page, q in P.items():
        back = page[:-1] + "v"
        if page[-1] != "r" or back not in P:
            continue
        a, b = float(q["position_percent"] or 0), float(P[back]["position_percent"] or 0)
        few = min(float(q["green_pixels"]), float(P[back]["green_pixels"])) < 500
        R.append({"Front": page, "Green on the front (% across)": f"{a:.0f}", "Back": back, "Green on the back (% across)": f"{b:.0f}", "Difference": f"{b - a:+.1f}",
                  "Result": "too little green" if few else "farther right on the back" if b - a > 5 else "farther left on the back" if b - a < -5 else "too close to call",
                  "Photo of the front": q["photo"], "Photo of the back": P[back]["photo"]})
    save("positions", R)
    print("   ", collections.Counter(q["Result"] for q in R))


def sheet_words():
    """Every first half of a plant sheet with every second half it could be paired with: the same writer, in the same bundle."""
    M = importlib.import_module("meaning")
    words = {p: [w for l in ls for w in l] for p, _, _, ls in M.voynich_pages()}
    sheets, groups = collections.defaultdict(list), collections.defaultdict(list)
    for q in rows(ROOT / "pages/holdout.tsv"):
        if q["set"] == "development" and q["section"] == "H":
            sheets[q["sheet"]].append(q)
    for v in sheets.values():
        if len(v) == 4 and len({q["hand"] for q in v}) == 1:
            groups[v[0]["sheet"][0], v[0]["hand"]].append(v)
    R = []
    for (bundle, hand), g in groups.items():
        for i, a in enumerate(g if len(g) > 1 else []):
            for j, b in enumerate(g):
                x, y = (words[s[0]["page"]] + words[s[1]["page"]] for s in (a, b[2:]))
                e = [sum("e" in w for w in z) / len(z) for z in (x, y)]
                R.append({"Bundle and writer": f"{ord(bundle) - 64}, writer {hand}", "First half": a[0]["page"][1:-1], "Second half": b[2]["page"][1:-1], "Really one sheet": "yes" if i == j else "no",
                          "Words they share (%)": f"{100 * len(set(x) & set(y)) / len(set(x) | set(y)):.4f}", "Words with e, first half (%)": pct(e[0]), "Words with e, second half (%)": pct(e[1])})
    save("sheet-words", R)


def strokes():
    save("strokes", [{"Text": WAYS.get(q["text"], q["text"]), "Letters counted": q["letters"], "Start with a curve (%)": pct(q["c-curve"]), "Start with a straight line (%)": pct(q["i-stroke"]),
                      "Tall (%)": pct(q["tall"]), "Other (%)": pct(q["other"])} for q in rows(ROOT / "strokes/letters.tsv")])


RULE = {"joining": "How much the end of a word tells you about the next word", "over_line": "The same, across the end of a line", "q_partner": "Words with and without q stay on the same pages",
        "two": "Two words in a row that come back", "three": "Three words in a row that come back", "three_far": "Three words that come back ten or more pages away", "different": "Different words",
        "long": "Long words near long words", "look": "Longer words near a look-alike", "guess": "How often you can guess the next letter", "front": "Words found with and without a first letter",
        **{f"near{i}": "Letters shared in the middle of words, " + s for i, s in enumerate(("next word", "2 to 3 words on", "4 or more words on", "straight below", "line below, 1 or 2 across", "line below, 3 or more across",
                                                                                         "2 lines down", "3 lines down", "4 to 6 lines down", "7 to 10 lines down"))}}


def plain(s):
    s = WAYS.get(s, s)
    for a, b in (("made: ", ""), ("Currier A", "pages written the first way"), ("Currier B", "pages written the second way"), (" (within the hand)", ", mixed up within the same writer"), ("shuffled", "mixed up"), ("Voynich ZL, A", "Voynich, pages written the first way"), ("Voynich ZL, B", "Voynich, pages written the second way"), ("Voynich ZL", "Voynich"),
                 ("Voynich IT, A", "Voynich, second typed copy, first way"), ("Voynich IT, B", "Voynich, second typed copy, second way"), ("Voynich IT", "Voynich, second typed copy"), ("Voynich RF", "Voynich, third typed copy"),
                 ("ZL: ", "Voynich: "), ("IT: ", "Voynich, second typed copy: "), ("fake scribe_seed", "quimqu's fake "), ("A into B", "first way into second way"), ("B bathing into B stars", "bathing pages into star pages")):
        s = s.replace(a, b)
    return re.sub(r"^fake (\d), B$", r"quimqu's fake \1", re.sub(r"^fake (\d)$", r"quimqu's fake \1", s))


pct = lambda v: f"{100 * float(v):.1f}"
dec = lambda v: f"{float(v):.3f}" if v else ""
kind = lambda v: KIND.get(v, v)
copy = lambda v: {"ZL": "Voynich", "IT": "Voynich, second typed copy"}.get(v, plain(v))
# table: (file in meaning/, or folder/file, its program, [(column there, name a stranger can read, how to write it)], which rows)
def maker_measure(key):
    names = {
        "joining": "Word endings and beginnings",
        "over_line": "Link across a line break",
        "q_partner": "With and without q on the same pages",
        "two": "Repeated pairs of words",
        "three": "Repeated groups of three words",
        "three_far": "Three words repeated far apart",
        "different": "Different words",
        "long": "Lengths of neighboring words",
        "look": "One letter off a recent word",
        "guess": "Guessing the next letter",
        "front": "Frequent with and without o",
    }
    if key.startswith("near"):
        places = ["next word", "2 or 3 words on", "4 or more words on", "straight below",
                  "one line down and 1 or 2 words across", "one line down and 3 or more words across",
                  "2 lines down", "3 lines down", "4 to 6 lines down", "7 to 10 lines down"]
        return "Letters in common in the middle, " + places[int(key[4:])]
    if key.startswith("same_"):
        letter = key[5:].replace("[ktpf]", "tall letters").replace("ch|sh", "ch or sh")
        return "Neighbors with similar counts of " + letter
    return names[key]


SAVED = {
    "made-up": ("measures", "meaning.py", [("text", "Text", plain), ("kind", "Kind", kind), ("p_madeup", "How made up it looks (0 to 1)", dec), ("compression", "How repetitive (lower is more)", dec), ("repeated_words", "Same word twice in a row (%)", pct)], None),
    "languages": ("languages", "meaning-languages.py", [("text", "Bible text", str), ("p_madeup", "How made up it looks (0 to 1)", dec), ("compression", "How repetitive (lower is more)", dec), ("repeated_words", "Same word twice in a row (%)", pct),
                  ("wordlen_autocorr_whole", "Long words near long words", dec), ("repeated_word_pairs", "Word pairs that come back (%)", pct), ("information_bits_per_word", "Words that stick to certain pages", dec), ("near_copies", "Look-alike words nearby (%)", pct)], None),
    "long-words": ("long-words", "long-words.py", [("text", "Text", plain), ("kind", "Kind", kind), ("words", "Words used", str), ("all", "Long words near long words", dec), ("not_one_off", "Leaving out words one letter apart", dec),
                   ("not_two_off", "Leaving out words two letters apart", dec), ("highest_shuffle_not_one_off", "Highest with the words mixed up", dec)], None),
    "long-words-ways": ("long-words-ways", "long-words-ways.py", [("text", "Text", plain), ("length", "By length", dec), ("rank", "By rank", dec), ("capped", "Lengths over 9 count as 9", dec), ("half", "Longest half", dec), ("third", "Longest third", dec), ("tenth", "Longest tenth", dec)], None),
    "topics": ("topics", "meaning.py", [("text", "Text", plain), ("kind", "Kind", kind), ("words", "Words", str), ("pages", "Pages", str), ("information_bits_per_word", "How much words stick to certain pages", dec)], None),
    "paragraphs": ("middles-topic", "middles.py", [("text", "Text", plain), ("letters", "Words with at least this many letters", str), ("lines_apart_up_to", "Lines apart, up to", str), ("paragraphs", "Paragraphs", str),
                   ("next_over_same", "Score (1 means a new paragraph changes nothing)", dec), ("low95", "Could be as low as", dec), ("high95", "Could be as high as", dec)], None),
    "pictures": ("pictures", "meaning.py", [("text", "Text", plain), ("words", "Words tested", str), ("likeness", "How alike the drawings are", dec), ("shuffled_pictures", "With the drawings mixed up", dec), ("p", "How often mixing did as well (%)", pct)], None),
    "look-alikes": ("filler", "filler.py", [("text", "Text", plain), ("kind", "Kind", kind), ("long_words", "Longer words used", str), ("near_copies", "Near a look-alike (%)", pct), ("shuffled", "With the words mixed up (%)", pct),
                    ("top", "Top half of pages", dec), ("bottom", "Bottom half of pages", dec), ("p", "How often luck gives that gap", dec)], None),
    "phrases": ("threes", "threes.py", [("three", "The three words", str), ("times", "Times", str), ("pages", "Pages", str), ("places", "Where (page/line:word of how many)", lambda v: v.replace("of", " of "))], None),
    "fake-rules": ("drift-playoff-3", "drift-playoff.py", [("round_or_rule", "What I measured", lambda v: RULE.get(v, v)), ("who", "The real pages", lambda v: v.replace("Voynich ", "")), ("average", "My fakes, average", str), ("spread", "My fakes, lowest to highest", str),
                   ("in_the_search", "quimqu's fakes, average", lambda v: v.replace("plain ", ""))], lambda q: q["leaves"] == "even" and q["round_or_rule"] in RULE),
    "word-pairs": ("best-fake-pairs", "best-fake.py", [("text", "Text", plain), ("replication", "Score", dec), ("pairs", "Pairs of words", str), ("words", "Words", str)], None),
    "undo-rules": ("undo-rules", "undo-rules.py", [("changes", "What I changed", str), ("words", "Different words left", str), ("ZL", "Voynich", dec), ("IT", "Voynich, second typed copy", dec), ("fakes", "quimqu's fakes, average", dec), ("fake_lowest", "Fakes, lowest", dec), ("fake_highest", "Fakes, highest", dec)], None),
    "shortened": ("shortened", "shortened.py", [("text", "Text", plain), ("words", "Words", str), ("look_alike", "Look-alike words nearby (%)", pct), ("guess_next", "Next letter guessed (%)", pct), ("long_near_long", "Long words near long words", dec),
                  ("pairs_share_line", "Pairs that keep sharing a line", dec), ("link", "Link between words", dec), ("over_line", "Link across lines", dec)], None),
    "two-spellings": ("a-into-b", "a-into-b.py", [("pair", "What I tried to turn into what", plain), ("apart", "How far apart to start", dec), ("after_20", "After up to 20 changes", dec), ("floor", "As close as it could get", dec), ("closed_20", "How much of the way (%)", lambda v: f"{100 * float(v):.0f}")], None),
    "hidden-letters": ("hidden-letters-controls", "hidden-letters.py", [("text", "Text", lambda v: {"German letter": "German I hid, first book", "German letter alike": "German I hid, second book", "German letter alike jumbled": "The second German book, letters jumbled first", "Latin letter alike": "Latin I hid", "Italian letter alike": "Italian I hid"}.get(v, plain(v))), ("groups", "Letter habits from", lambda v: v.split(":")[0].replace("-back", " backwards")), ("gain", "How much word order helps", dec), ("same_ends", "The same with look-alike words swapped", dec), ("beyond_spelling", "What is left (higher is more like hidden letters)", dec), ("letters_found", "How much of the hidden letters it found (0 to 1)", dec)], None),
    "line-code": ("line-code", "line-code.py", [("text", "Text", str), ("code", "What picks the secret alphabet", lambda v: {"before": "the last letter of the word before (first letters only)", "word": "the word's number in the line (first letters only)", "whole": "the word's number in the line (every letter)", "letter": "the letter's number in the line"}[v]), ("undo", "How much simpler the text gets when I undo the code", dec), ("habit", "The same from habits alone, with no code", dec), ("right", "Letters it put back right (0 to 1)", lambda v: v)], None),
    "hidden-many": ("hidden-letters-many+hidden-letters-many-ours+hidden-letters-many-langs", "hidden-letters.py", [("text", "Text", plain), ("groups", "Letter habits it was held to", lambda s: s.split("-")[0]), ("gain", "How much word order helps", dec), ("same_ends", "The same with look-alike words swapped", dec), ("beyond_spelling", "What is left (higher is more like hidden letters)", dec), ("letters_found", "Share of the hidden letters it got right", str)], None),
    "hidden-hard": ("hidden-letters-hard", "hidden-letters.py", [("text", "Text", plain), ("gain", "How much word order helps", dec), ("same_ends", "The same with look-alike words swapped", dec), ("beyond_spelling", "What is left (higher is more like hidden letters)", dec), ("letters_found", "Share of the hidden letters it got right", str)], None),
    "hidden-part": ("hidden-letters-part", "hidden-part.py", [("text", "Text", plain), ("gain", "How much word order helps", dec), ("same_ends", "The same with look-alike words swapped", dec), ("beyond_spelling", "What is left (higher is more like hidden letters)", dec)], None),
    "line-beat": ("line-beat", "line-beat.py", [("text", "Text", str), ("lines", "Lines", str), ("steady", "How uneven the lines are (lower is steadier)", dec), ("letters_1", "Vowels picked from one half of the pages", str), ("letters_2", "Vowels picked from the other half", str)], None),
    "syllable-lists": ("syllable-lists", "line-beat.py", [("text", "Text", str), ("long_words", "Words of four letters or more", str), ("near_look_alike", "Near a look-alike (%)", str), ("mixed_up", "The same with the words mixed up (%)", str)], None),
    "drawing-gap": ("drawing-gap", "drawing-gap.py", [("text", "Text", str), ("lines", "Lines with one drawing", str), ("luck", "Right by luck", str), ("middle", "Always guessing the middle", str), ("place", "Using only the place in the line", str), ("words", "Using only the words", str), ("both", "Using both", str)], None),
    "joins-avoid": ("joins-avoid", "joins-avoid.py", [("text", "Text", str), ("one", "One writer", str), ("other", "Compared with", str), ("joins", "Joins they both had room for", str), ("avoided", "Joins the first one avoids", str), ("below_chance_too", "The other writes those less than chance too", str), ("avoided_too", "The other avoids them too", str), ("together", "How alike all their joins are (1 is the same)", str)], None),
    "joins-avoid-list": ("joins-avoid-list", "joins-avoid.py", [("join", "Word ending, then word start", str), *((f"writer_{i}", f"Writer {i}: found, of what luck gives", str) for i in range(1, 6))], None),
    "same-company": ("same-company", "same-company.py", [("text", "Text", lambda v: v.replace(" letter alike jumbled", " letters, jumbled so they say nothing").replace(" letter alike", " in a code, version 2").replace(" letter,", " in a code, version 1,").replace("hid2 ", "").replace("back-full ", "").replace("first2 ", "").replace("two-back ", "")), ("kind", "Kind", lambda v: {"our fake": "a fake I made", "fake": "someone else’s fake", "coded book": "real words in a code", "language": "real text"}.get(v, v)), ("words_used", "Words used, about", str), ("signs_allowed_for", "Letters of spelling allowed for", str), ("words_scored", "Common words scored", str), ("score", "Score (0.5 is a guess, 1 is always itself)", str), ("mixed", "The same, words of each page mixed up", str)], None),
    "skip-words": ("skip-words", "skip-words.py", [("text", "Text", lambda v: v.replace("planted words", "a Bible I hid, a word for a word").replace("planted letters", "a Bible I hid, a word for a letter").replace("every 2", "in every 2nd word").replace("every 3", "in every 3rd word").replace("every 5", "in every 5th word").replace("every 8", "in every 8th word").replace("new at each book", "counted straight through").replace("new at each", "counting again at each")), ("words", "Words", str), ("biggest_gap", "Score", str), ("mixed_books_reach", "Score you can get by accident", str), ("every", "Best try: every how many words", str), ("counting_again_at_each", "Counting again at each", str), ("start_on", "Starting on word", str)], None),
    "card-holes": ("card-holes", "card-holes.py", [("text", "Text", lambda v: v.replace("planted words", "a Bible under a card, a word for a word").replace("planted letters", "a Bible under a card, a word for a letter").replace("1 word in", "holes over 1 word in")), ("spots", "How I found the spot", lambda v: v.replace("counted", "counting words").replace("measured", "how far along the line")), ("words", "Words used", str), ("score", "Score", str), ("same_word_in_same_spot", "Same word in the same spot, out of 100", str), ("mixed", "The same, mixed up", str)], None),
    "line-sorted": ("line-sorted", "line-sorted.py", [("text", "Text", lambda v: re.sub(r"my fake \((plain|back-full|first2) (\d)\)", lambda m: "my fake, version " + {"plain": "1", "back-full": "2", "first2": "3"}[m[1]] + ", copy " + m[2], v)), ("same_word_twice_on_a_line", "Times a word came back on its line", str), ("side_by_side", "How many were side by side, out of 100", str), ("side_by_side_mixed", "Side by side after mixing each line, out of 100", str), ("in_order", "Pairs of words in the best order, out of 100", str), ("in_order_mixed", "In order after mixing each line, out of 100", str), ("in_order_inside", "Without the first and last word of each line", str)], None),
    "doubled-words": ("doubled-words", "doubled-words.py", [("text", "Text", lambda v: re.sub(r"^(hid2|back-full|first2|two-back) (?:my fake|full|first2) (\d)", lambda m: "my fake, version " + {"hid2": "1", "back-full": "2", "first2": "3", "two-back": "4"}[m[1]] + ", copy " + m[2], v).replace(" letter alike jumbled", " with every word scrambled, so it says nothing").replace(" letter alike", " in a code, version 2").replace(" letter", " in a code, version 1").replace("hid2 ", "") if v.startswith(("hid2", "back-full", "first2", "two-back")) else v), ("kind", "Kind", lambda v: {"our fake": "a fake I made", "fake": "someone else’s fake", "coded book": "real words in a code", "language": "real text"}.get(v, v)), ("word_twice_on_a_line", "Times a word came back on its line", str), ("side_by_side", "How many were side by side, out of 100", str), ("mixed", "The same, each line mixed up", str), ("times", "One divided by the other", str), ("times_low", "Lowest it might be", str), ("times_high", "Highest it might be", str)], None),
    "mixed-lines": ("mixed-lines", "mixed-lines.py", [("text", "Text", str), ("word_twice_on_a_line", "Times a word came back on its line", str), ("joined", "How much one word’s last letter tells about the next word’s first", str), ("mixed", "What the last letter tells after mixing each line", str), ("mixed_most", "The most of 200 mixes", str), ("joined_reached", "The same, in lines I put together by the letters", str), ("twice", "Copies side by side, out of 100", str), ("twice_mixed", "Copies side by side after mixing each line, out of 100", str), ("twice_joined", "The same, lines put together by the letters", str), ("twice_joined_low", "Lowest of 20 tries", str), ("twice_joined_high", "Highest of 20 tries", str)], None),
    "pairs-left": ("pairs-left", "pairs-left.py", [("text", "Text", lambda v: {"German letter": "German in a code, version 1", "German letter alike": "German in a code, version 2", "Italian letter alike": "Italian in a code, version 2", "Latin letter alike": "Latin in a code, version 2"}.get(v, v)), ("letters_kept", "Letters kept on each side", str), ("words", "Words", str), ("pairs", "Pairs of words counted", str), ("left", "Score (1 means nothing but letters)", str), ("same_in_halves", "How alike the two halves of the book are (1 is the same)", str), ("least", "What you can get by accident", str)], None),
    "what-is-left": ("what-is-left", "what-is-left.py", [("text", "Text", lambda v: {"German letter": "German in a code, version 1", "German letter alike": "German in a code, version 2", "Italian letter alike": "Italian in a code, version 2", "Latin letter alike": "Latin in a code, version 2"}.get(v, v)), ("kept", "Rules kept", lambda v: ", ".join({"meet": "last letter and next first letter", "two": "two letters on each side", "length": "word lengths", "place": "place on the line", "start": "first letters", "end": "last letters", "alike": "look-alikes"}[x] for x in v.split(" + "))), ("score", "Score (1 means nothing but the rules)", str), ("same_in_halves", "How alike the two halves of the book are (1 is the same)", str)], None),
    "code-or-fake": ("code-or-fake", "code-or-fake.py", [("text", "Text", str), ("tables", "Tries", str), ("score", "Score (1 means nothing but the rules)", str), ("lowest", "Lowest", str), ("highest", "Highest", str), ("same_in_halves", "How alike the two halves of the book are (1 is the same)", str)], None),
    "stretch-code": ("stretch-code", "stretch-code.py", [("text", "Text", lambda v: v.replace("every 1 pages", "every page")), ("pages_in_a_stretch", "Pages in a row", str), ("pairs_that_came_back", "Word pairs that came back", str), ("more", "How many more than the rules explain (0.5 is half again as many)", str), ("spreads", "How far outside an accident (over 3 is a lot)", str)], None),
    "page-key": ("page-key", "page-key.py", [("text", "Text", lambda v: v.replace(", laid out as way A", ", on pages as long as the first way’s").replace(", laid out as way B", ", on pages as long as the second way’s").replace("way A", "first way").replace("way B", "second way")), ("pages", "Pages", str), ("pages_that_fit_better_with_two_signs_traded", "Pages that fit better with two letters traded", str), ("best_trade_bits", "Biggest gain (over 10 counts)", str), ("planted_found", "Share found of pages I traded letters on", str), ("unplanted_flagged", "Share flagged by mistake", str)], None),
    "coin-code": ("coin-code", "coin-code.py", [("text", "Text", lambda v: v.replace("planted, new at each book", "a message I hid, straight through the book").replace("planted, new at each", "a message I hid, starting again at each").replace(", all", ", in every pick").replace(", half", ", on every other page")), ("picks_between", "Picking between", str), ("picks", "Picks", str), ("biggest_gap_cut_at", "Starting again at each", str), ("group_of", "Picks in a group", str), ("gap", "Biggest score", str), ("top_of_all", "How often mixing the picks does as well (1 is always)", str)], None),
    "steady-swaps": ("steady-swaps", "steady-swaps.py", [("text", "Text", lambda v: v.replace(" letter alike jumbled", " in a code, version 3").replace(" letter alike", " in a code, version 2").replace(" letter,", " in a code, version 1,")), ("kind", "Kind", str), ("place", "Where in the word", str), ("one", "One letter", str), ("other", "The other", str), ("rests", "Words that take both or either", str), ("words", "Times written", str), ("share", "Share with the other", str), ("uneven", "How much the word decides (0 is a coin toss)", str)], lambda q: float(q["uneven"]) < .25),
    "steady-swaps-all": ("steady-swaps", "steady-swaps.py", [("text", "Text", lambda v: v.replace(" letter alike jumbled", " in a code, version 3").replace(" letter alike", " in a code, version 2").replace(" letter,", " in a code, version 1,")), ("kind", "Kind", str), ("place", "Where in the word", str), ("one", "One letter", str), ("other", "The other", str), ("rests", "Words that take both or either", str), ("words", "Times written", str), ("share", "Share with the other", str), ("uneven", "How much the word decides (0 is a coin toss)", str)], None),
    "steady-swaps-ch-sh": ("steady-swaps-ch-sh", "steady-swaps.py", [("text", "Text", str), ("rest", "Rest of the word", str), ("ch", "Times with ch", str), ("sh", "Times with sh", str), ("share", "Share with sh", str)], None),
    "steady-swaps-short": ("steady-swaps-short", "steady-swaps.py", [("text", "Text", lambda v: v.replace(" letter alike jumbled", " in a code, version 3").replace(" letter alike", " in a code, version 2").replace(" letter,", " in a code, version 1,")), ("kind", "Kind", lambda v: {"in a code": "real words in a code I made", "fake or code": "other people’s fakes and codes", "coin toss": "Latin I changed"}.get(v, v)), ("stretches", "Pieces of 5,334 words", str), ("pairs", "Pairs of letters", str), ("under", "Close to a coin toss", str), ("under_share", "Share close to a coin toss (%)", str), ("lowest", "Lowest score", str), ("middle", "Middle score", str)], None),
    "merge-swaps": ("merge-swaps", "merge-swaps.py", [("text", "Text", lambda v: {"Latin letter": "Latin in a code, version 1", "German letter": "German in a code, version 1", "Italian letter": "Italian in a code, version 1"}.get(v, v.replace(" letter alike jumbled", " in a code, version 3").replace(" letter alike", " in a code, version 2"))), ("kind", "Kind", lambda v: {"in a code": "real words in a code with extra signs", "in my code": "real words in a harder code I made"}.get(v, v)), ("letters", "Letters used", str), ("signs", "Signs at the start", str), ("joins", "Joins it made", str), ("right", "Joins that were right", str), ("joined", "Signs it joined", str), ("before", "How much word order matters, before", str), ("after", "After joining", str), ("random", "After joining signs at random", str), ("random_top", "The highest of 5 random tries", str)], None),
    "word-order": ("word-order", "word-order.py", [("text", "Text", lambda v: {"Latin letter": "Latin in a code, version 1", "German letter": "German in a code, version 1", "Italian letter": "Italian in a code, version 1"}.get(v, v.replace(" letter alike jumbled", " in a code, version 3").replace(" letter alike", " in a code, version 2"))), ("kind", "Kind", lambda v: {"in a code": "real words in a code I made", "fake or code": "other people’s fakes and codes", "coin toss": "Latin I changed"}.get(v, v)), ("letters", "Letters used", str), ("bits_a_word", "How hard each word is to guess", str), ("order", "Harder by this much with the whole book mixed up", str), ("page", "With only each page mixed up", str)], None),
    "label-words": ("label-words", "label-words.py", [("text", "Text", lambda v: {"latin-macer": "Latin plant poem (Macer)", "french-menagier": "French household book (Menagier)"}.get(v, v)), ("labels", "Labels", str), ("words", "Words searched", str), ("real", "Found with the real spaces (%)", str), ("lengths", "Found with the spaces moved at random (%)", str), ("rule1", "Found with spaces put by one letter on each side (%)", str), ("rule1_top", "The highest of 60 tries (%)", str), ("rule2", "Found with spaces put by two letters on each side (%)", str), ("rule2_top", "The highest of 60 tries, two letters (%)", str)], None),
    "label-words-list": ("label-words-list", "label-words.py", [("text", "Text", str), ("label", "Label", str), ("where", "Page and label number", str), ("times", "Times it’s a whole word in the paragraphs", str), ("in_text", "In the paragraphs?", str)], None),
    "long-lines": ("long-lines", "long-lines.py", [("text", "Text", str), ("page", "Page", str), ("line", "Line", str), ("words", "Words in it", str), ("m_at", "Which words end in m", str), ("the_line", "The line", str)], None),
    "reading-paths": ("reading-paths", "word-order.py", [("text", "Text", str), ("left to right, inside a line", "Left to right, inside a line", dec), ("right to left, inside a line", "Right to left, inside a line", dec), ("end of a line to the start of the next", "End of a line to the start of the next", dec), ("end of a line to the end of the next (back and forth)", "End of a line to the end of the next (back and forth)", dec), ("start of a line to the start of the next", "Start of a line to the start of the next", dec), ("down, to the word below", "Down, to the word below", dec), ("up, to the word above", "Up, to the word above", dec), ("every other word", "Every other word", dec), ("end of a line to the start two lines down", "End of a line to the start two lines down", dec), ("end of a line to the start of the line above", "End of a line to the start of the line above", dec)], None),
    "letter-groups": ("letter-groups", "letter-groups.py", [("text", "Text", str), ("kind", "Kind", lambda v: {"in a code": "real words in a code I made"}.get(v, v)), ("letters_are", "What counts as a letter", str), ("vowels", "The vowels it picks", str), ("share", "Share of the letters, %", str), ("mixed", "Taking turns, over luck, %", str), ("none", "Words with no vowel, %", str), ("steady", "Same in both halves, %", str), ("neighbor", "How much the next letter gives it away", str), ("next", "Bits to guess the next letter", str)], None),
    "spaces-by-rule": ("spaces-by-rule", "letter-groups.py", [("text", "Text", str), ("kind", "Kind", lambda v: {"in a code": "real words in a code I made"}.get(v, v)), ("letters_are", "What counts as a letter", str), ("change", "Words that change length, %", str), *((f"real{i}", f"{i}{' or more' if i == 10 else ''} long, real", str) for i in (1, 2, 3, 10)), *((f"rule{i}", f"{i}{' or more' if i == 10 else ''} long, by rule", str) for i in (1, 2, 3, 10))], None),
    "half-meaning": ("half-meaning", "half-meaning.py", [("text", "Text", str), ("kind", "Kind", str), ("pairs", "Pairs of letters", str), ("toss", "Close to a coin toss, %", str), ("order", "What word order is worth, bits", str), ("neighbor", "How much the next letter gives a vowel away", str), ("next", "Bits to guess the next letter", str), ("different", "Different words in 1,000", str), ("twice", "Same word twice in a row, in 1,000", str)], None),
    "half-meaning-words": ("half-meaning-words", "half-meaning.py", [("place", "Place", str), ("word", "Name", str)], None),
    "flower-mark": ("evidence/flower-mark", "none", [("compared_with", "Compared with", str), ("kind", "What I looked at", str), ("how", "How", str), ("result", "Result", str)], None),
    "line-poems": ("joins-outside", "joins-outside.py", [("text", "Text", str), ("kind", "Kind", str), ("breaks", "Line breaks counted", str), ("inside", "Link inside a line", str), ("across", "Link across the line break", str), ("kept", "How much is left (%)", str), ("kept_cut_at_seven", "How much is left if I cut every seven words (%)", str)], None),
    "far-letters": ("far-letters", "far-letters.py", [("kind", "Kind", str), ("text", "Text", str), ("pairs", "Pairs of words", str), ("touching", "Link between the touching letters", str), ("far", "Link between the far letters", str), ("luck", "Highest far link by luck", str), ("far_share", "Far link next to the touching one (%)", str), ("firsts", "Link between the two first letters", str), ("lasts", "Link between the two last letters", str)], None),
    "code-choices": ("code-choices", "code-choices.py", [("way", "Way of writing copied", str), ("unit", "What each made-up word stands for", str), ("choices", "Made-up words to pick from", str), ("cares", "How often the writer picks the best fit (%)", str), ("touching", "Link between the touching letters", str), ("far", "Link between the far letters", str), ("far_lowest", "Lowest of 9 books", str), ("far_highest", "Highest of 9 books", str)], None),
    "list-size": ("list-size", "list-size.py", [("kind", "Kind", str), ("text", "Text", str), ("words", "Words counted", str), ("different", "Different words", str), ("once", "Used once", str), ("once_share", "Used once (%)", str), ("at_least", "Guess at the whole list, or more", str), ("new_in_second_half", "Words in one half of the pages that aren’t in the other (%)", str)], None),
    "parts-sort": ("parts-sort", "parts-sort.py", [("kind", "Kind", str), ("text", "Text", str), ("score", "How much the groups help, in bits a part", dec), ("inside", "Inside a word", dec), ("across", "Across a space", dec), ("across_traded", "Across a space, with words traded on their page", dec), ("order", "What the order of words adds", dec), ("found", "Share of the hidden letters found, over luck", str)], None),
    "parts-sort-scribes": ("parts-sort-scribes", "parts-sort-scribes.py", [("pages", "Pages", str), ("text", "Text", str), ("words", "Words", str), ("across", "Across a space", dec), ("across_traded", "Across a space, with words traded on their page", dec), ("spread_traded", "How much that moves from one trade to the next", dec), ("order", "What the order of words adds", dec)], None),
    "parts-sort-lead": ("parts-sort-lead", "parts-sort-lead.py", [("pages", "Pages", str), ("text", "Text", str), ("words", "Words", str), ("order", "What the order of words adds", dec), ("one_word_further", "The same, one word further on", dec), ("over_a_line_end", "The same, over the end of a line", dec), ("order, cut half", "Words cut in half", dec), ("order, cut after the first sign", "Words cut after the first letter", dec), ("order, cut before the last two signs", "Words cut before the last two letters", dec)], None),
    "parts-sort-lead-back": ("parts-sort-lead-back", "parts-sort-lead.py", [("pages", "Pages", str), ("text", "Text", str), ("words", "Words", str), ("order", "What the order of words adds, knowing the last letter", dec), ("order_two_signs_back", "Knowing the last two letters", dec), ("order_three_signs_back", "Knowing the last three letters", dec)], None),
    "parts-sort-lead-parts": ("parts-sort-lead-parts", "parts-sort-lead.py", [("end_of_a_word", "End of a word", str), ("start_of_the_next", "Start of the next word", str), ("times", "Times they stand together", str), ("times_after_trading", "Times after the words trade places", str)], None),
    "parts-sort3": ("parts-sort3", "parts-sort3.py", [("kind", "Kind", str), ("text", "Text", str), ("across", "Across a space", dec), ("across_traded", "Across a space, with words traded on their page", dec), ("order", "What the order of words adds", dec), ("found", "Share of the hidden letters found, over luck", str)], None),
    "fake-two-back": ("fake-two-back", "fake-two-back.py", [("pages", "Pages", str), ("text", "Text", str), ("words", "Words", str), ("across", "Across a space", dec), ("across_traded", "Across a space, with words traded on their page", dec), ("order", "What the order of words adds", dec)], None),
    "fake-back-rules": ("fake-back-rules", "fake-back-rules.py", [("set", "Set", str), ("fake", "Fake", str), ("two_signs_back", "Fits words to the last two letters before them", str), ("leaves", "Leaves it was scored on", str), ("score", "How far from the Voynich on 27 rules (lower is closer)", str)], lambda q: q["score"]),
    "two-back-where": ("two-back-where", "two-back-where.py", [("pages", "Pages", str), ("text", "Text", str), ("words", "Words", str), ("first sign", "First letter of the next word", dec), ("first two signs", "Its first two letters", dec), ("first three signs", "Its first three", dec), ("first four signs", "Its first four", dec), ("an e after the tall letter", "Whether an e follows its tall letter", dec), ("how many e", "How many e it has", dec), ("last two signs", "Its last two letters", dec), ("the whole word", "The whole word", dec), ("first sign, over a line end", "First letter, over a line end", dec), ("line ends", "Line ends counted", str)], None),
    "habit-or-message": ("habit-or-message", "habit-or-message.py", [("pages", "Pages", str), ("text", "Text", str), ("pairs", "Pairs of words", str),
        ("its first two signs about the next word's first sign, last two signs known", "First two letters about the next word’s first letter, last two letters known", dec),
        ("its first two signs about the next word's first two signs, last two signs known", "About its first two letters", dec),
        ("the whole word about the next word's first sign, last two signs known", "The whole word about the next word’s first letter", dec),
        ("its first two signs about the next word's first sign, last three signs known", "First two letters about the next word’s first letter, last three letters known", dec),
        ("its first sign about the next word's first sign, last two signs known", "First letter about first letter, last two letters known", dec),
        ("of that, from pairs that start the same", "Of that, from pairs that start the same", dec), ("of that, from pairs that start differently", "From pairs that start differently", dec),
        ("the pair of first signs that adds the most", "The pair of first letters that adds the most", str), ("what that pair adds", "What that pair adds", dec), ("what is left without it", "What is left without it", dec)], None),
    "sh-or-word": ("sh-or-word", "sh-or-word.py", [("book", "Book", str), ("pages", "Pages", str), ("the rest of the word", "The rest of the word", str), ("times the sh word stands before a word", "Times the sh word stands before a word", str), ("a q word follows the sh word (%)", "A q word follows it (%)", str), ("times the ch word does", "Times the ch word does", str), ("a q word follows the ch word (%)", "A q word follows that one (%)", str), ("sh wins", "sh wins", str)], None),
    "para-ends": ("para-ends", "line-self.py", [("pages", "Pages", str), ("where the word is", "Where the word is", str), ("words", "Words", str), *((f"ends in {c} (%)", f"Ends in {c} (%)", str) for c in "ymgnlrsod")], None),
    "line-self": ("line-self", "line-self.py", [("book", "Book", str), ("pages", "Pages", str), ("pairs of lines", "Pairs of lines", str), ("first half and its own second half", "How alike the first half of a line is to its own second half (1 is the same letters)", str), ("first half and the next line's second half", "How alike it is to the second half of the next line", str), ("difference", "Difference", str), ("standard error", "How much that difference could be off by", str)], None),
    "word-gaps": ("word-gaps", "line-self.py", [("book", "Book", str), ("pages", "Pages", str), ("repeats counted", "Repeats counted", str), ("share within 30 words (%)", "Repeats that come within 30 words of the last use (%)", str), ("the same with each page's words in random order (%)", "The same with each page’s words in random order (%)", str), ("times as many", "Times as many", str)], None),
    "grille-trace": ("grille-trace", "grille-trace.py", [("book", "Book", str), ("pages", "Pages", str), ("part of the word", "Part of the word", str), ("runs that come back", "Runs of four that come back within 5,000 words", str), ("most at one distance", "The most that come back at one same distance", str), ("that distance, in words", "That distance, in words", str), ("the same with each page's words in random order", "The same with each page’s words in random order", str), ("the most in 30 tries", "The most in 30 random orders", str)], None),
    "ink-bands": ("ink-bands", "ink-bands.py", [("page", "Page", str), ("patch", "Which writing", str), ("kind of writing", "Kind of writing", str), ("how much darker than parchment in blue light", "How much light the ink soaks up in blue light", str), *((f"left at {b} nm", f"Share left at {b} nm", str) for b in (470, 505, 535, 570, 625, 700, 735, 780, 870, 940)), ("left at 625 nm, the darkest third of the ink", "Share left at 625 nm, the darkest third of the ink", str), ("left at 625 nm, the lightest third", "Share left at 625 nm, the lightest third", str)], None),
    "circle-centers": ("circle-centers", "circle-centers.py", [("page", "Page", str), ("ring", "Ring, from the outside in", str), ("radius, in pixels of the full photo", "Radius, in pixels of the photo", str), ("angles where the line was found (%)", "Share of the way round where I could follow the line (%)", str), ("center off from the middle of the centers (% of the largest radius)", "How far its center is from the middle of all five centers (% of the biggest ring’s radius)", str), ("line strays from a true circle (% of its radius)", "How far the line strays from a true circle (% of its radius)", str)], None),
    "note-pair": ("note-pair", "note-pair.py", [("text", "Text", str), ("kind of pair", "Kind of pair", str), ("pairs", "Pairs", int), ("found again elsewhere", "Found again somewhere else", int), ("found again (%)", "Found again (%)", float)], None),
    "note-17r": ("note-17r", "note-17r.py", [("text", "Text", str), ("what", "What I found", str), ("page", "Page", str), ("words", "The words", str), ("changes", "Letters changed", str)], None),
    "own-spellings": ("own-spellings", "own-spellings.py", [("text", "Text", str), ("pages", "Pages or chapters", int), ("pages with a word of their own, near-spellings counted (%)", "Have a word of their own (%)", int), ("same, words in random order (%)", "With the words mixed up (%)", int), ("top of the random range (%)", "Highest you’d expect with the words mixed up (%)", int)], None),
    "prison-sickness": ("prison-sickness", "prison-sickness.py", [("text", "Text", str), ("name", "Name", str), ("prison word", "Prison word", str), ("sickness words", "Sickness words near it", str), ("the passage", "The passage", str)], None),
    "plant-names-key": ("plant-names-key", "plant-names-key.py", [("text", "Text", str), ("pages", "Pages", int), ("fit", "How close the words get to names", float), ("fit with the plants on the wrong pages", "The same with plants on the wrong pages", float), ("wrong pages that fit as well", "Times the wrong pages did as well", str), ("new pages read right", "New pages where it picked the right plant", str)], None),
    "plant-names-anywhere": ("plant-names-anywhere", "plant-names-anywhere.py", [("text", "Text", str), ("pages", "Pages", int), ("fit", "How close the words get to names", float), ("fit with the plants on the wrong pages", "The same with plants on the wrong pages", float), ("wrong pages that fit as well", "Times the wrong pages did as well", str), ("new pages read right", "New pages where it picked the right plant", str)], None),
    "plant-names-all": ("plant-names-all", "plant-names-all.py", [("text", "Text", str), ("pages", "Pages", int), ("fit", "How close the words get to names", float), ("fit with the plants on the wrong pages", "The same with plants on the wrong pages", float), ("wrong pages that fit as well", "Times the wrong pages did as well", str), ("new pages read right", "New pages where it picked the right plant", str)], None),
    "plant-names-recheck": ("plant-names-recheck", "plant-names-recheck.py", [("text", "Text", str), ("pages", "Pages", int), ("fit", "How close the words get to names", float), ("fit with the plants on the wrong pages", "The same with plants on the wrong pages", float), ("wrong pages that fit as well", "Times the wrong pages did as well", str), ("new pages read right", "New pages where it picked the right plant", str)], None),
    "prose-lines": ("prose-lines", "prose-lines.py", [
        ("text", "Line lengths from", str), ("sample", "Sample", int),
        ("source", "Words from", str), ("omitted", "Line left out", str),
        ("pairs", "Comparisons", int), ("points", "Points", str),
        ("percent", "Right (%)", str)], None),
    "star-swap": ("star-swap", "star-swap.py", [
        ("group", "Which openings I took from Takahashi", str),
        ("swaps", "How many I changed", int),
        ("pairs", "Pairs", int),
        ("points", "Points", str),
        ("percent", "Percent right", str),
        ("low", "Lowest percent after mixing", str),
        ("mean", "Average after mixing", str),
        ("high", "Highest after mixing", str),
    ], None),
    "star-doubt": ("star-doubt", "star-doubt.py", [
        ("copy", "Typed copy", str),
        ("spaces", "At a doubtful gap", str),
        ("changed", "Openings changed", int),
        ("lost", "Words lost from those openings", int),
        ("trial", "Mix number (0 for original)", int),
        ("pairs", "Pairs", int),
        ("points", "Points", str),
        ("percent", "Percent right", str),
    ], None),
    "which-first": ("which-first", "which-first.py", [
        ("text", "Book", str),
        ("words", "Words inside lines", int),
        ("pairs", "Pairs tested", int),
        ("points", "Points", str),
        ("right", "Percent right", str),
        ("moved", "Percent of places with a different word after mixing", str),
        ("low", "Lowest percent right after mixing", str),
        ("mean", "Average after mixing", str),
        ("high", "Highest after mixing", str),
        ("gap", "Difference in percentage points", str),
        ("matches", "Mixes that did as well or better", int),
    ], None),
    "same-neighbors": ("same-neighbors", "same-neighbors.py", [
        ("text", "Book", str),
        ("selection", "Which pairs", str),
        ("pairs", "Pairs tested", int),
        ("points", "Points", str),
        ("right", "Percent right", str),
        ("moved", "Percent of tested pairs turned around", str),
        ("low", "Lowest percent right after mixing", str),
        ("mean", "Average after mixing", str),
        ("high", "Highest after mixing", str),
        ("gap", "Difference in percentage points", str),
        ("matches", "Mixes that did as well or better", int),
    ], None),
    "book-initial": ("book-initial", "book-initial.py", [
        ("pair", "First letters", str),
        ("groups", "Pairs of spellings", int),
        ("trial", "Mix number (0 for original)", int),
        ("files", "Files tested", int),
        ("first", "Cases for the first letter", int),
        ("first_hits", "Points for the first letter", str),
        ("second", "Cases for the second letter", int),
        ("second_hits", "Points for the second letter", str),
        ("right", "Average of the two percentages right", str),
    ], None),
    "blind-initial": ("blind-initial", "blind-initial.py", [
        ("pair", "First letters", str),
        ("groups", "Pairs of spellings", int),
        ("trial", "Mix number (0 for original)", int),
        ("files", "Files tested", int),
        ("first", "Cases for the first letter", int),
        ("first_hits", "Points for the first letter", str),
        ("second", "Cases for the second letter", int),
        ("second_hits", "Points for the second letter", str),
        ("right", "Average of the two percentages right", str),
    ], None),
    "whose-word": ("whose-word", "whose-word.py", [
        ("pair", "First letters", str),
        ("label", "Dictionary entries", str),
        ("groups", "Pairs of spellings", int),
        ("files", "Files tested", int),
        ("first", "Cases for the first letter", int),
        ("first_hits", "Points for the first letter", str),
        ("second", "Cases for the second letter", int),
        ("second_hits", "Points for the second letter", str),
        ("right", "Average of the two percentages right", str),
        ("low", "Lowest percent after mixing", str),
        ("high", "Highest after mixing", str),
        ("example", "Example and dictionary numbers", str),
    ], None),
    "votes-apart": ("votes-apart", "votes-apart.py", [
        ("trial", "Mix number (0 for original)", int),
        ("files", "Files compared", int),
        ("weight", "Sum of the smaller counts", int),
        ("shared", "Percent right for shared entries", str),
        ("separate", "Percent right for separate entries", str),
        ("difference", "Difference in percentage points", str),
    ], None),
    "across-books": ("across-books", "across-books.py", [
        ("kind", "What I mixed", str),
        ("trial", "Mix number", int),
        ("same", "Pairs sharing an entry", int),
        ("other", "Pairs with different entries", int),
        ("left", "Percent matching for shared entries", str),
        ("right", "Percent matching for different entries", str),
        ("diff", "Difference in percentage points", str),
    ], None),
    "stack-check": ("stack-check", "stack-check.py", [
        ("text", "Text", str),
        ("pages", "Pages or columns", int),
        ("pairs", "Matches of six", int),
        ("slide", "Expected moving the starts", str),
        ("lines", "Expected moving whole lines", str),
        ("ties", "Line mixes doing as well", int),
        ("stretches", "Counting each stretch once", int),
        ("single", "Stretches expected moving lines", str),
        ("matches", "Line mixes doing as well on stretches", int),
    ], None),
    "stack-edges": ("stack-edges", "stack-edges.py", [
        ("text", "Text", str),
        ("style", "Currier group", str),
        ("pages", "Pages", int),
        ("size", "Signs in each run", int),
        ("trim", "Signs left off each end", int),
        ("swap", "Which lines could trade places", str),
        ("pairs", "Matches of six", int),
        ("slide", "Expected moving the starts", str),
        ("lines", "Expected moving whole lines", str),
        ("ties", "Line mixes doing as well", int),
        ("stretches", "Counting each stretch once", int),
        ("single", "Stretches expected moving lines", str),
        ("matches", "Line mixes doing as well on stretches", int),
        ("changing", "Pages where the stretch count changed", int),
    ], None),
    "stack-share": ("stack-share", "stack-share.py", [
        ("text", "Text", str),
        ("pages", "Pages or columns", int),
        ("kept", "With repeats at both distances", int),
        ("near", "Repeats one line down", int),
        ("same", "Lined up one line down", int),
        ("far", "Repeats two to five lines down", int),
        ("aligned", "Lined up two to five lines down", int),
        ("first", "Average percent lined up one line down", str),
        ("later", "Average percent lined up farther down", str),
        ("gap", "Difference in percentage points", str),
        ("low", "Low end after drawing pages again", str),
        ("high", "High end after drawing pages again", str),
    ], None),
    "maker-lines": ("maker-lines", "maker-lines.py", [
        ("text", "Book", str),
        ("style", "Kind of writing", str),
        ("pages", "Pages", int),
        ("lines", "Pairs of lines", int),
        ("repeats", "Repeats one line down", int),
        ("aligned", "Lined up one line down", int),
        ("far", "Repeats farther down", int),
        ("far_same", "Lined up farther down", int),
        ("rate", "Repeats per 100 pairs of lines", str),
        ("percent", "Percent lined up one line down", str),
        ("later", "Percent lined up farther down", str),
        ("per100", "Lined up per 100 pairs of lines", str),
    ], None),
    "maker-try": ("maker-try", "maker-try.py", [
        ("leaves", "Which leaves", str),
        ("version", "How I wrote it", str),
        ("seed", "Starting number", int),
        ("rate_a", "A repeats per 100 pairs of lines", str),
        ("near_a", "A percent lined up one line down", str),
        ("far_a", "A percent lined up farther down", str),
        ("rate_b", "B repeats per 100 pairs of lines", str),
        ("near_b", "B percent lined up one line down", str),
        ("far_b", "B percent lined up farther down", str),
        ("error", "How far off on average", str),
    ], None),
    "maker-rules": ("maker-rules", "maker-rules.py", [
        ("rule", "What I counted", lambda v: "Three words that come back at least five places away in the list of pages" if v=="three_far" else RULE.get(v, v) if not v.startswith("same_") else "Neighboring words have similar counts of " + v[5:].replace("[ktpf]", "tall letters").replace("ch|sh", "ch or sh")),
        ("target", "Voynich", str),
        ("step", "Size of one step", str),
        ("usual", "Usual maker", str),
        ("old_error", "Usual error", str),
        ("changed", "Copy more", str),
        ("new_error", "Error copying more", str),
    ], None),
    "stack-boxes": ("stack-boxes", "stack-boxes.py", [
        ("style", "Kind of writing", str),
        ("distance", "How far down", str),
        ("places", "Starts checked", int),
        ("pages", "Pages with repeats", int),
        ("pairs", "Repeated pairs", int),
        ("typed", "Line up by counting signs", int),
        ("measured", "Line up on the page", int),
        ("both", "Line up both ways", int),
        ("mean", "Average after trading places", str),
        ("low", "Fewest after trading", str),
        ("high", "Most after trading", str),
        ("matches", "Tries with as many or more", int),
    ], None),
    "maker-both": ("maker-both", "maker-both.py", [
        ("leaves", "Which leaves", str),
        ("version", "How I wrote it", lambda v: {"Usual":"Usual maker", "More":"Copy more", "Closer":"Look closer", "More and closer":"Both changes"}[v]),
        ("seed", "Book number", int),
        ("repeats", "Error on repeats", str),
        ("previous", "Error on the 27 tests", str),
    ], None),
    "stack-width": ("stack-width", "stack-width.py", [
        ("style", "Kind of writing", str),
        ("kind", "Where the repeats start", str),
        ("width", "How many signs apart I allowed", str),
        ("pairs", "Pairs", str),
        ("hits", "Line up", int),
        ("traded", "Average after trading places", str),
        ("high", "Tries out of 500 as high", int),
        ("most", "Most on any one page", int),
        ("page", "Page with the biggest extra count", str),
        ("rest", "Extra count without that page", str),
    ], None),
    "maker-above": ("maker-above", "maker-above.py", [
        ("leaves", "Which leaves", str),
        ("version", "Where I favored the line above", str),
        ("seed", "Book number", int),
        ("target", "Repeats in B per 100 pairs of lines", str),
        ("rate", "Repeats in my fake B", str),
        ("repeats", "Error on repeats", str),
        ("previous", "Error on 27 earlier tests", str),
        ("miss", "How far I missed in B", str),
    ], None),
    "stack-margin": ("stack-margin", "stack-margin.py", [
        ("scope", "Where I looked", str),
        ("page", "Page", str),
        ("top", "First line", str),
        ("bottom", "Next line", str),
        ("distance", "Distance across in sign widths", str),
        ("others", "Other pairs", int),
        ("half", "Within half a sign", int),
        ("one", "Within one sign", int),
        ("two", "Within two signs", int),
    ], None),
    "stack-frame": ("stack-frame", "stack-frame.py", [
        ("page", "Page", str),
        ("top", "Upper line", str),
        ("bottom", "Lower line", str),
        ("upper", "First start in the source", str),
        ("lower", "Second start in the source", str),
        ("width", "Usual sign width", str),
        ("gap", "Gap in sign widths", str),
        ("fitted1", "First start on the scan", str),
        ("fitted2", "Second start on the scan", str),
        ("length", "Shortest match in words", str),
        ("near", "Other pairs nearby", str),
        ("raw", "Same start in the source", str),
        ("same", "Same start on the scan", str),
    ], None),
    "maker-split": ("maker-split", "maker-split.py", [
        ("leaves", "Which leaves", str),
        ("version", "Who wrote it", str),
        ("seed", "Book number", int),
        ("target", "Repeats in B per 100 pairs of lines", str),
        ("rate", "Repeats in my fake B", str),
        ("repeats", "Error on repeats", str),
        ("previous", "Error on 27 earlier tests", str),
        ("miss", "How far I missed in B", str),
    ], None),
    "stack-steps": ("stack-steps", "stack-steps.py", [
        ("page", "Page", str),
        ("boxes", "Words measured", str),
        ("distinct", "Different starting places", str),
        ("smallest", "Smallest gap", str),
        ("unit", "Step between marks", str),
        ("width", "Usual sign width", str),
        ("share", "One step in sign widths", str),
        ("low", "Smallest possible gap if rounded", str),
        ("high", "Largest possible gap if rounded", str),
        ("near", "Other pairs nearby", str),
        ("equal", "Pairs on the same mark", str),
    ], None),
    "stack-ruler": ("stack-ruler", "stack-ruler.py", [
        ("book", "Text", str),
        ("kind", "Where", str),
        ("pairs", "Repeats", str),
        ("exact", "Ties before rounding", str),
        ("tied", "Ties after rounding", str),
        ("half", "Within half a letter", str),
        ("half_round", "Within half after rounding", str),
        ("one", "Within one letter", str),
        ("one_round", "Within one after rounding", str),
    ], None),
    "maker-pair": ("maker-pair", "maker-pair.py", [
        ("seed", "Book number", str),
        ("version", "Writer", str),
        ("calls", "Single words taken to copy", str),
        ("above", "From the line above", str),
        ("close", "From near the same spot above", str),
        ("lines", "Pairs of lines checked", str),
        ("repeats", "Repeats", str),
        ("align", "Line up", str),
        ("rate", "Repeats per 100 pairs", str),
        ("share", "Percent that line up", str),
    ], None),
    "maker-all-lines": ("maker-all-lines", "maker-all-lines.py", [
        ("seed", "Book number", str),
        ("version", "Writer", str),
        ("close", "Picked from nearby above", str),
        ("pairs", "Pairs of lines", str),
        ("repeats", "Repeated stretches", str),
        ("hit", "Line up", str),
        ("percent", "Percent that line up", str),
        ("same", "Same word in the same place", str),
        ("near", "Same word within one place", str),
    ], None),
    "maker-room": ("maker-room", "maker-room.py", [
        ("group", "Which pages", str),
        ("book", "Text", str),
        ("scope", "Lines I kept", str),
        ("pages", "Pages or columns", str),
        ("lines", "Lines", str),
        ("overall", "All together", str),
        ("within", "On the same page", str),
        ("shuffled", "Average after mixing", str),
        ("lower", "Mixes as low out of 100", str),
    ], None),
    "room-pairs": ("room-pairs", "room-pairs.py", [
        ("group", "Which pages", str),
        ("book", "Text", str),
        ("extra", "Extra words", str),
        ("pages", "Pages or columns", str),
        ("pairs", "Pairs of lines", str),
        ("shorter", "Pages with shorter words", str),
        ("mean", "Change per word", str),
        ("first", "First word", str),
        ("middle", "Middle words", str),
        ("last", "Last word", str),
        ("total", "Whole line", str),
    ], None),
    "room-margin": ("room-margin", "room-margin.py", [
        ("change", "How far the margin can move", str),
        ("seed", "Book number", str),
        ("method", "How I wrote it", str),
        ("extra", "Extra words", str),
        ("pages", "Pages", str),
        ("pairs", "Pairs of lines", str),
        ("shorter", "Pages with shorter words", str),
        ("mean", "Change per word", str),
        ("first", "First word", str),
        ("middle", "Middle words", str),
        ("last", "Last word", str),
        ("total", "Whole line", str),
        ("over", "Lines past 45 places", str),
    ], None),
    "maker-fit": ("maker-fit", "maker-fit.py", [
        ("leaves", "Which leaves", str),
        ("version", "Change", str),
        ("seed", "Book number", str),
        ("plant", "Plant pages in A", str),
        ("other", "Other pages", str),
        ("fakeplant", "Made-up plants in A", str),
        ("fakeother", "Other made-up pages", str),
        ("miss", "Error on word lengths", str),
        ("repeats", "Error on repeats", str),
        ("earlier", "Error on 27 earlier tests", str),
    ], None),
    "maker-kept": ("maker-kept", "maker-kept.py", [
        ("seed", "Book number", str),
        ("version", "Writer", str),
        ("choices", "Picked nearby above", str),
        ("same", "Still spelled the same", str),
        ("six", "Also at least six signs", str),
        ("aligned", "Also line up by sign", str),
        ("available", "With another word to check", str),
        ("next", "Match the next word above", str),
    ], None),
    "maker-choice": ("maker-choice", "maker-choice.py", [
        ("choose", "Number I picked on", str),
        ("number", "Number I checked", str),
        ("version", "Writer", str),
        ("picked", "Did I pick this writer?", str),
        ("earlier", "Error on 27 tests", str),
        ("repeats", "Error on repeats", str),
    ], None),
    "room-next": ("room-next", "room-next.py", [
        ("method", "How I wrote it", str),
        ("change", "How far the margin can move", str),
        ("book", "Book", str),
        ("pages", "Pages or columns", str),
        ("pairs", "Pairs of lines", str),
        ("actual", "Next words too long per 100", str),
        ("other", "Other first words too long per 100", str),
        ("extra", "Difference per 100", str),
        ("link", "Space left and next word length", str),
    ], None),
    "room-edge": ("room-edge", "room-edge.py", [
        ("change", "How far the edge moves", str),
        ("seed", "Book number", str),
        ("ruler", "How I measured", str),
        ("edge", "Right edge", str),
        ("order", "Which lines", str),
        ("lines", "Pairs of lines", str),
        ("first", "Only the first word too long", str),
        ("second", "Only the second too long", str),
        ("mixed", "Difference for other openings per 100", str),
        ("extra", "Extra difference per 100", str),
    ], None),
    "maker-plant": ("maker-plant", "maker-plant.py", [
        ("leaves", "Which leaves", str),
        ("version", "Change", str),
        ("seed", "Book number", str),
        ("plant", "Plant pages in A", str),
        ("other", "Other pages", str),
        ("fakeplant", "Made-up plants in A", str),
        ("fakeother", "Other made-up pages", str),
        ("miss", "Error on word lengths", str),
        ("repeats", "Error on repeats", str),
        ("earlier", "Error on 27 earlier tests", str),
    ], None),
    "room-steady": ("room-steady", "room-steady.py", [
        ("phase", "Which test", str),
        ("change", "How far the margin moves", str),
        ("page", "Page", str),
        ("number", "Pages", str),
        ("cutoff", "Most spread allowed", str),
        ("spread", "Typical spread in sign widths", str),
        ("passed", "Pages within the limit", str),
    ], None),
    "maker-sets": ("maker-sets", "maker-sets.py", [
        ("n", "Books used to pick each writer", str),
        ("groups", "Ways to choose", str),
        ("usual", "Usual writer won", str),
        ("separate", "Two writers won", str),
        ("above", "Looking up more won", str),
        ("old", "Error on the 27 tests", str),
        ("repeats", "Error on repeats", str),
        ("first", "Share winning again on the 27", str),
        ("second", "Share winning on repeats", str),
    ], None),
    "room-ink": ("room-ink", "room-ink.py", [
        ("page", "Page", str),
        ("line", "Line", str),
        ("box", "End of box", str),
        ("faint", "Last mark including faint ones", str),
        ("dark", "Last darker mark", str),
        ("width", "Pixels per sign", str),
        ("error", "Gap in sign widths", str),
        ("darker", "Gap for the darker marks", str),
        ("wrong", "Gap with other boxes", str),
    ], None),
    "room-marks": ("room-marks", "room-marks.py", [
        ("page", "Page", str),
        ("line", "Line I looked at", str),
        ("mark", "What I saw there", str),
        ("box", "Box ends at", str),
        ("dark", "Mark at", str),
        ("gap", "Gap in signs", str),
        ("own", "Close to the right box", str),
        ("other", "Close to other boxes", str),
        ("pairs", "Lines with room below", str),
        ("here", "Close on the line", str),
        ("between", "Close in the gap", str),
    ], None),
    "room-rail": ("room-rail", "room-rail.py", [
        ("page", "Page", str),
        ("lines", "Lines checked", str),
        ("distinct", "Different ends", str),
        ("same", "Most ends at one mark", str),
        ("prior", "Most at one mark a word earlier", str),
        ("widths", "Different widths of the last word", str),
        ("gap", "Middle gap in the source units", str),
    ], None),
    "room-justify": ("room-justify", "room-rail.py", [
        ("change", "How far the edge moves", str),
        ("method", "How I used the space", str),
        ("edge", "Right edge", str),
        ("pairs", "Line pairs", str),
        ("first", "Only the first too long", str),
        ("second", "Only the second too long", str),
        ("extra", "Extra points per 100", str),
    ], None),
    "labels-near": ("labels-near", "labels-near.py", [
        ("spaces", "Doubtful spaces", str),
        ("book", "Writing", str),
        ("group", "Pages compared", str),
        ("pages", "Pages", str),
        ("labels", "Labels", str),
        ("here", "Matches here", str),
        ("other", "Expected elsewhere", str),
        ("percent", "Deals as good or better (%)", str),
    ], None),
    "labels-plant": ("labels-plant", "labels-plant.py", [
        ("pages", "Pages with a planted word", str),
        ("trials", "Trials", str),
        ("hits", "Average matches", str),
        ("other", "Average on other pages", str),
        ("low", "Trials with 17 or fewer", str),
        ("flags", "Trials that stood out", str),
        ("present", "Words already there", str),
        ("diff", "Unequal lengths", str),
    ], None),
    "labels-rare": ("labels-rare", "labels-rare.py", [
        ("pages", "Pages with a planted word", str),
        ("trials", "Trials", str),
        ("average", "Average matches", str),
        ("low", "Trials with two or fewer", str),
        ("found", "Trials that stood out", str),
        ("earlier", "Using all words", str),
    ], None),
    "labels-readers": ("labels-readers", "labels-readers.py", [
        ("line", "Label", str),
        ("original", "Zandbergen and Landini", str),
        ("pages", "Pages", str),
        ("it", "Takahashi", str),
        ("itmatch", "Here in Takahashi?", str),
        ("itpages", "Takahashi pages", str),
        ("rf", "Reference copy", str),
        ("rfmatch", "Here in the reference?", str),
        ("rfpages", "Reference pages", str),
    ], None),
    "pages-apart": ("pages-apart", "pages-apart.py", [
        ("test", "Comparison", str),
        ("book", "Writing", str),
        ("pages", "Center pages", str),
        ("books", "Books", str),
        ("same", "Same section", str),
        ("other", "Other section", str),
        ("difference", "Difference", str),
        ("higher", "Books favoring same section", str),
    ], None),
    "pages-sheet": ("pages-sheet", "pages-sheet.py", [
        ("scope", "Pages compared", str),
        ("book", "Word pile", str),
        ("centers", "Center pages", str),
        ("trials", "Books", str),
        ("same", "Same section", str),
        ("other", "Other section", str),
        ("diff", "Difference", str),
        ("hits", "Books at least as far ahead", str),
    ], None),
    "pages-trios": ("pages-trios", "pages-sheet.py", [
        ("center", "Center page", str),
        ("same", "Same section", str),
        ("other", "Other section", str),
        ("leaf", "On the same leaf", str),
        ("sheet", "On the same sheet", str),
        ("first", "Words shared within section", str),
        ("second", "Words shared across sections", str),
    ], None),
    "pages-boundary": ("pages-boundary", "pages-boundary.py", [
        ("scope", "Pages compared", str),
        ("switch", "Change of section", str),
        ("count", "Changes", str),
        ("groups", "Sets of three", str),
        ("real", "Extra words shared", str),
        ("dummy", "Average for fakes", str),
        ("ashigh", "Fakes at least as high in 500", str),
    ], None),
    "pages-bundles": ("pages-bundles", "pages-bundles.py", [
        ("limit", "Fewest words", str),
        ("type", "Section names", str),
        ("pages", "Pages", str),
        ("sheets", "Sheet groups", str),
        ("mixed", "With two or more sections", str),
        ("bundles", "Gathering groups", str),
        ("both", "With several sections", str),
        ("usable", "Usable groups", str),
    ], None),
    "pages-fold": ("pages-fold", "pages-fold.py", [
        ("kind", "Writing", str),
        ("bundle", "Gathering", str),
        ("triples", "Sets of three", str),
        ("books", "Books", str),
        ("same", "Same sheet", str),
        ("other", "Other sheet", str),
        ("extra", "Extra shared words", str),
        ("wins", "Books favoring same sheet", str),
    ], None),
    "pages-trade": ("pages-trade", "pages-trade.py", [
        ("omit", "Gathering left out", str),
        ("groups", "Gatherings", str),
        ("gap", "Extra words shared", str),
        ("random", "After mixing", str),
        ("wins", "Gatherings favoring the sheet", str),
        ("tries", "Tries", str),
        ("high", "As big a lead", str),
        ("many", "As many gatherings", str),
    ], None),
    "stack-twins": ("stack-twins", "stack-twins.py", [
        ("edge", "Left edge", str),
        ("slip", "Slip on line five", str),
        ("rule", "How I started", str),
        ("lines", "Lines", str),
        ("identical", "Same in both books", str),
        ("repeats", "Matching starts", str),
        ("tied", "Exact ties", str),
        ("half", "Within half a letter", str),
        ("rounded", "Ties after rounding", str),
    ], None),
    "stack-span": ("stack-span", "stack-span.py", [
        ("book", "Writing", str),
        ("limit", "Widths within this many letters", str),
        ("rows", "Lines apart", str),
        ("pairs", "Pairs of lines", str),
        ("inner", "Repeats inside", str),
        ("aligned", "In line inside", str),
        ("start", "Repeated starts", str),
        ("left", "In line at the start", str),
    ], None),
    "labels-first": ("labels-first", "labels-first.py", [
        ("type", "Matches kept", str),
        ("labels", "Labels", str),
        ("hits", "On first lines", str),
        ("lines", "Expected from random lines", str),
        ("percent", "As many or more (%)", str),
        ("words", "Expected from mixed words", str),
        ("tied", "As many or more in 2,000", str),
    ], None),
    "labels-lines": ("labels-lines", "labels-lines.py", [
        ("book", "Other copy", str),
        ("page", "Page", str),
        ("hits", "Matches", str),
        ("diff", "Labels spelled differently", str),
        ("other", "Other labels", str),
        ("changed", "Other labels spelled differently", str),
        ("line", "Same line", str),
        ("split", "Same line with spaces split", str),
        ("starts", "First lines", str),
        ("same", "Same first line", str),
        ("separate", "Same first line with spaces split", str),
    ], None),
    "labels-agree": ("labels-agree", "labels-agree.py", [
        ("rule", "What I kept", str),
        ("movable", "Labels I could trade", str),
        ("sensitive", "Labels that could lose agreement", str),
        ("agree", "All 17 agree", str),
        ("total", "Ways to pick 17", str),
        ("percent", "Share (%)", str),
    ], None),
    "labels-herbal": ("labels-herbal", "labels-herbal.py", [
        ("kind", "Names included", str),
        ("method", "Where I looked", str),
        ("names", "Headings", str),
        ("own", "Found again", str),
        ("other", "Expected elsewhere", str),
        ("high", "As many in 10,000 tries", str),
    ], None),
    "herba-pairs": ("herba-pairs", "herba-pairs.py", [
        ("word", "Word after herba", str),
        ("count", "Times", str),
        ("entries", "Entries", str),
        ("exact", "Exact names", str),
        ("numbers", "Entry numbers", str),
    ], None),
    "labels-beside": ("labels-beside", "labels-beside.py", [
        ("book", "Writing", str),
        ("side", "Side", str),
        ("labels", "Label matches", str),
        ("most", "Most pages", str),
        ("ties", "Words tied for most", str),
        ("word", "Word", str),
        ("average", "Average best after mixing", str),
        ("high", "As many in 2,000 tries", str),
    ], None),
    "rs-endings": ("rs-endings", "rs-endings.py", [
        ("copy", "Other copy", str),
        ("unit", "Where", str),
        ("pair", "Two endings", str),
        ("words", "Words compared", str),
        ("either", "Ending in either", str),
        ("changed", "Any different ending", str),
        ("forward", "First to second", str),
        ("reverse", "Second to first", str),
        ("pages", "Pages with a switch", str),
    ], None),
    "rs-check": ("rs-check", "rs-check.py", [
        ("copy", "Other copy", str),
        ("unit", "Where", str),
        ("changed", "Different endings", str),
        ("rs", "Between r and s", str),
        ("next", "Next most frequent pair", str),
        ("number", "Times", str),
        ("expected", "Random average", str),
        ("peak", "Most by chance", str),
        ("high", "As many in 5,000", str),
    ], None),
    "rs-same": ("rs-same", "rs-same.py", [
        ("where", "Where", str),
        ("count", "Words", str),
        ("it", "Takahashi differs", str),
        ("rf", "Reference differs", str),
        ("both", "Both differ", str),
        ("random", "Average after mixing", str),
        ("high", "As many in 10,000 tries", str),
    ], None),
    "rs-places": ("rs-places", "rs-places.py", [
        ("line", "Line", str),
        ("place", "Word number", str),
        ("hand", "Hand", str),
        ("original", "Zandbergen and Landini", str),
        ("other", "Other two copies", str),
        ("ending", "Last two letters", str),
        ("times", "Times in the comparison", str),
    ], None),
    "rs-before": ("rs-before", "rs-before.py", [
        ("pair", "Ending", str),
        ("total", "Words ending that way", str),
        ("hits", "Both copies differ", str),
        ("pages", "Pages affected", str),
        ("expected", "Expected after mixing", str),
        ("high", "As many words", str),
        ("spread", "As many pages", str),
        ("any", "As many for any ending", str),
    ], None),
    "rs-search": ("rs-search", "rs-search.py", [
        ("scope", "Pages used", str),
        ("words", "Words compared", str),
        ("kinds", "Endings", str),
        ("marked", "Disputed words", str),
        ("pair", "Most unusual ending", str),
        ("hits", "Times disputed", str),
        ("alone", "For that ending alone (%)", str),
        ("trials", "As unusual in 20,000", str),
        ("all", "For any ending (%)", str),
    ], None),
    "rs-align": ("rs-align", "rs-align.py", [
        ("where", "Position agrees from", str),
        ("count", "Words compared", str),
        ("it", "Takahashi differs", str),
        ("rf", "RF differs", str),
        ("both", "Both differ", str),
        ("random", "Both by chance", str),
        ("high", "As many in 10,000", str),
        ("ends", "Words ending in as", str),
        ("hits", "Both read ar", str),
    ], None),
    "rs-room": ("rs-room", "rs-room.py", [
        ("match", "Words I can trade", str),
        ("both", "Shared disagreements", str),
        ("free", "Can move apart", str),
        ("low", "Fewest possible", str),
        ("high", "Most possible", str),
        ("average", "Average by chance", str),
        ("chance", "As many as I found (%)", str),
    ], None),
    "rs-twice": ("rs-twice", "rs-twice.py", [
        ("match", "How I matched the words", str),
        ("count", "Words", str),
        ("both", "Shared disagreements", str),
        ("groups", "Words with both readings on a page", str),
        ("pairs", "Pairs to look at", str),
        ("chance", "As many shared disagreements by chance (%)", str),
    ], None),
    "rs-foot": ("rs-foot", "rs-foot.py", [
        ("hand", "Hand", str),
        ("rword", "Word ending in r", str),
        ("rloc", "Line and place for r", str),
        ("rxy", "Right edge and middle for r", str),
        ("rspot", "Picture of r", str),
        ("rgrade", "Foot of r", str),
        ("sword", "Word ending in s", str),
        ("sloc", "Line and place for s", str),
        ("sxy", "Right edge and middle for s", str),
        ("sspot", "Picture of s", str),
        ("sgrade", "Foot of s", str),
    ], None),
    "rs-again": ("rs-again", "rs-again.py", [
        ("which", "Pictures and look", str),
        ("count", "Pairs", str),
        ("yes", "Down for r and up for s", str),
        ("reverse", "Other way", str),
        ("same", "Same shape", str),
        ("miss", "Unclear", str),
        ("types", "Spellings that differed", str),
        ("high", "As strong", str),
        ("ways", "Ways to swap", str),
    ], None),
    "rs-together": ("rs-together", "rs-together.py", [
        ("hand", "Hand", str),
        ("total", "Pairs anywhere", str),
        ("words", "Spellings with both on a page", str),
        ("together", "Pairs on one page", str),
        ("unseen", "Both pictures new", str),
        ("expected", "Average by chance", str),
        ("high", "As many in 10,000", str),
        ("low", "As few in 10,000", str),
    ], None),
    "joins-hands": ("joins-hands", "joins-hands.py", [
        ("text", "Book or hands", str),
        ("rules", "Pairs to watch", str),
        ("inside", "Spaces in lines", str),
        ("hit", "Matches in lines", str),
        ("delta", "Extra points per 100 in lines", str),
        ("high", "As high in 1,000", str),
        ("across", "Line breaks", str),
        ("used", "Matches at breaks", str),
        ("change", "Extra points per 100 at breaks", str),
        ("large", "As high at breaks in 1,000", str),
    ], None),
    "joins-chance": ("joins-chance", "joins-chance.py", [
        ("pair", "Letters", str),
        ("hand", "Hand", str),
        ("direction", "Inside lines", str),
        ("seen", "At breaks", str),
        ("expected", "Average by chance", str),
        ("low", "Fewest possible", str),
        ("high", "Most possible", str),
        ("chance", "At least that far that way (%)", str),
        ("power", "Chance of catching a change (%)", str),
    ], None),
    "joins-carry": ("joins-carry", "joins-carry.py", [
        ("pair", "Letters", str),
        ("hand", "Hand", str),
        ("inside", "Inside a line", str),
        ("random", "Inside by chance", str),
        ("breaks", "At a break", str),
        ("before", "Expected if the habit lasts", str),
        ("after", "After choosing the pair", str),
        ("rare", "As far that way (%)", str),
        ("continuous", "False alarms (%)", str),
        ("reset", "Caught a restart (%)", str),
    ], None),
    "joins-k": ("joins-k", "joins-k.py", [
        ("copy", "Copy", str),
        ("where", "Line breaks", str),
        ("nk", "n then k inside", str),
        ("yk", "y then k inside", str),
        ("n", "n then k across", str),
        ("y", "y then k across", str),
        ("pages", "Pages where it can change", str),
        ("expect", "Expected n then k across", str),
        ("chance", "As many n then k across (%)", str),
    ], None),
    "joins-nine": ("joins-nine", "joins-nine.py", [
        ("line", "Line beginning", str),
        ("zl", "Zandbergen and Landini", str),
        ("it", "Takahashi", str),
        ("rf", "RF", str),
        ("shorter", "Without k", str),
        ("count", "Times without k", str),
        ("whole", "With k", str),
        ("pool", "Comparisons", str),
        ("matches", "Matches without k", str),
    ], None),
    "joins-short": ("joins-short", "joins-short.py", [
        ("kind", "Opening words", str),
        ("where", "Where I looked", str),
        ("count", "Words", str),
        ("usable", "With comparisons", str),
        ("whole", "Found with k", str),
        ("short", "Found without k", str),
        ("expected", "Expected without k", str),
        ("chance", "As many in the draws (%)", str),
    ], None),
    "joins-trade": ("joins-trade", "joins-trade.py", [
        ("line", "Line", str),
        ("ending", "Previous ending", str),
        ("word", "Opening", str),
        ("short", "Shorter word on page", str),
        ("options", "Possible trades", str),
        ("hit", "Choices giving a match", str),
        ("ways", "Choices including itself", str),
    ], None),
    "joins-other": ("joins-other", "joins-other.py", [
        ("section", "Text", str),
        ("hand", "Hand", str),
        ("starts", "Openings with k", str),
        ("options", "With a possible trade", str),
        ("found", "Matches among those", str),
        ("all", "Matches among all", str),
    ], None),
    "joins-tall": ("joins-tall", "joins-tall.py", [
        ("copy", "Typed copy", str),
        ("section", "Section", str),
        ("hand", "Hand", str),
        ("type", "Paragraph", str),
        ("sign", "Letter", str),
        ("lines", "Lines", str),
        ("actual", "At the start", str),
        ("expected", "Mixed within lines", str),
        ("words", "Words after the first", str),
        ("inside", "Of those starting that way", str),
    ], None),
    "joins-second": ("joins-second", "joins-second.py", [
        ("group", "Copies agree on", str),
        ("letter", "Letter", str),
        ("lines", "Lines", str),
        ("first", "First word", str),
        ("expected", "Expected first", str),
        ("usable", "With a second word", str),
        ("second", "Second word", str),
        ("chance", "Expected second", str),
        ("low", "As few in 10,000", str),
        ("high", "As many in 10,000", str),
    ], None),
    "maker-overlap": ("maker-overlap", "maker-overlap.py", [
        ("version", "Writer", str),
        ("kind", "Which repeats", str),
        ("runs", "Repeats", str),
        ("hit", "Cross a copy", str),
        ("same", "Word kept", str),
        ("changed", "Word changed", str),
        ("both", "Both kinds", str),
        ("word", "One word copied", str),
        ("memory", "Word remembered", str),
        ("offset", "Same place in word", str),
        ("shift", "One word over", str),
        ("two", "Two words over", str),
    ], None),
    "maker-spread": ("maker-spread", "maker-spread.py", [
        ("seed", "Book number", str),
        ("setting", "Writer", str),
        ("test", "Test", maker_measure),
        ("target", "Manuscript", str),
        ("score", "Made up", str),
        ("diff", "Difference in steps", str),
        ("capped", "Squared with limit", str),
        ("open", "Squared without limit", str),
    ], None),
    "maker-reach": ("maker-reach", "maker-reach.py", [
        ("seed", "Book", str),
        ("version", "Writer", str),
        ("kind", "Repeats", str),
        ("runs", "Count", str),
        ("direct", "At least one sign", str),
        ("entire", "All six signs", str),
        ("signs", "Signs in copies", str),
        ("indirect", "Shared source", str),
        ("moved", "At least one if shifted", str),
        ("allmoved", "All six if shifted", str),
    ], None),
    "maker-wrap": ("maker-wrap", "maker-wrap.py", [
        ("seed", "Book", str),
        ("paragraphs", "Paragraphs changed", str),
        ("test", "Test", maker_measure),
        ("old", "Usual score", str),
        ("new", "Moved breaks", str),
        ("before", "Squared miss before", str),
        ("after", "Squared miss after", str),
    ], None),
    "maker-whole": ("maker-whole", "maker-whole.py", [
        ("seed", "Book", str),
        ("version", "Writer", str),
        ("kind", "Words in the repeat", str),
        ("matches", "To inspect", str),
        ("copies", "All six copied", str),
        ("shifted", "Moved one word", str),
    ], None),
    "whole-places": ("whole-places", "whole-places.py", [
        ("style", "Writing", str),
        ("upper", "Upper line", str),
        ("u", "Word above", str),
        ("lower", "Lower line", str),
        ("v", "Word below", str),
        ("first", "Sign above", str),
        ("second", "Sign below", str),
        ("words", "Spelling", str),
        ("it", "Also in Takahashi", str),
        ("rf", "Also in RF", str),
    ], None),
    "maker-pairs": ("maker-pairs", "maker-pairs.py", [
        ("name", "Writer", str),
        ("seed", "Book", str),
        ("total", "Repeats", str),
        ("largest", "Most frequent pair", str),
        ("ten", "Next ten pairs", str),
        ("less", "Leave out one", str),
        ("fewer", "Leave out eleven", str),
        ("mixed", "Repeats after mixing", str),
        ("biggest", "Top pair after mixing", str),
        ("next", "Next ten after mixing", str),
    ], None),
    "maker-breaks": ("maker-breaks", "maker-breaks.py", [
        ("seed", "Book", str),
        ("width", "Width (%)", str),
        ("kind", "Where", str),
        ("count", "Spaces", str),
        ("link", "Link in bits", str),
    ], None),
    "maker-few": ("maker-few", "maker-few.py", [
        ("seed", "Book", str),
        ("twice", "Used twice", str),
        ("more", "Used more", str),
        ("twoheld", "Twice with ends held", str),
        ("moreheld", "More with ends held", str),
        ("twomix", "Twice after mixing all", str),
        ("moremix", "More after mixing all", str),
    ], None),
    "whole-ink": ("whole-ink", "whole-ink.py", [
        ("top", "Upper line", str),
        ("lower", "Lower line", str),
        ("word", "Word", str),
        ("gap", "Lines apart", str),
        ("kind", "Page", str),
        ("x", "Left edge above", str),
        ("y", "Left edge below", str),
        ("diff", "Shift to the right", str),
        ("width", "Typical width", str),
        ("match", "Within one sign", str),
        ("tight", "Five pixels less", str),
        ("loose", "Five pixels more", str),
    ], None),
    "whole-books": ("whole-books", "whole-books.py", [
        ("writer", "Writer", str),
        ("seed", "Book", str),
        ("matches", "Words lined up", str),
        ("first", "Both at line starts", str),
        ("rest", "Other matches", str),
    ], None),
    "whole-slope": ("whole-slope", "whole-slope.py", [
        ("upper", "Upper line", str),
        ("lower", "Lower line", str),
        ("lines", "Lines apart", str),
        ("type", "Page", str),
        ("slope", "Slope", str),
        ("depth", "Vertical gap", str),
        ("raw", "Shift", str),
        ("distance", "Along the writing", str),
        ("page", "Sign on page", str),
        ("word", "Sign in word", str),
    ], None),
    "whole-rare": ("whole-rare", "whole-rare.py", [
        ("writer", "Writer", str),
        ("set", "Books", str),
        ("times", "Times elsewhere", str),
        ("count", "Pairs", str),
        ("copies", "Direct copies", str),
        ("share", "Percent copied", str),
        ("shifted", "Source moved", str),
    ], None),
    "whole-counts": ("whole-counts", "whole-counts.py", [
        ("style", "Style", str),
        ("gap", "Lines apart", str),
        ("top", "Above", str),
        ("bottom", "Below", str),
        ("word", "Word", str),
        ("zl", "ZL pair", str),
        ("here", "ZL same style", str),
        ("other", "ZL other style", str),
        ("it", "IT pair", str),
        ("here2", "IT same style", str),
        ("other2", "IT other style", str),
        ("rf", "RF pair", str),
        ("here3", "RF same style", str),
        ("other3", "RF other style", str),
    ], None),
    "whole-first": ("whole-first", "whole-first.py", [
        ("writer", "Writer", str),
        ("times", "Times elsewhere", str),
        ("pairs", "Pairs", str),
        ("start", "Both first", str),
        ("startcopy", "First and copied", str),
        ("rest", "Rest", str),
        ("copies", "Copies in rest", str),
    ], None),
    "first-neighbors": ("first-neighbors", "first-neighbors.py", [
        ("copy", "Reading", str),
        ("gaps", "Uncertain gaps", str),
        ("starts", "Paragraph starts", str),
        ("kind", "Words", str),
        ("options", "Word and page pairs", str),
        ("seen", "Neighboring matches", str),
        ("mean", "Shuffled average", str),
        ("high", "As many in 20,000", str),
    ], None),
    "whole-differences": ("whole-differences", "whole-differences.py", [
        ("reader", "Reading", str),
        ("top", "Line above", str),
        ("before", "Before it", str),
        ("upper", "Word", str),
        ("start", "Sign number", str),
        ("bottom", "Line below", str),
        ("earlier", "Before it below", str),
        ("lower", "Lower word", str),
        ("next", "Sign number below", str),
        ("match", "Same match", str),
    ], None),
    "first-books": ("first-books", "first-books.py", [
        ("sample", "Lines used", str),
        ("text", "Text", str),
        ("name", "Gaps or book", str),
        ("pages", "Pages", str),
        ("lines", "Lines", str),
        ("alike", "First words alike", str),
        ("options", "Long rare repeats", str),
        ("adjacent", "Neighbors", str),
        ("words", "Used 3 to 5 times", str),
        ("only", "Always first", str),
        ("long", "Long on two or more pages", str),
        ("first", "Long and always first", str),
    ], None),
    "first-swap": ("first-swap", "first-swap.py", [
        ("text", "Reading", str),
        ("variant", "Gaps or book", str),
        ("group", "Keep together", str),
        ("keep", "First signs fixed", str),
        ("words", "Eligible words", str),
        ("first", "Always first", str),
        ("certain", "Forced first", str),
        ("expected", "Average if mixed", str),
        ("excess", "Extra", str),
    ], None),
    "first-hands": ("first-hands", "first-hands.py", [
        ("source", "Reading", str),
        ("variant", "Gaps or book", str),
        ("words", "Eligible words", str),
        ("first", "Only first", str),
        ("more", "Several hands", str),
        ("morefirst", "Several and first", str),
        ("one", "One hand", str),
        ("onefirst", "One and first", str),
        ("unclear", "Unclear", str),
        ("unclearfirst", "Unclear and first", str),
    ], None),
    "loop-readings": ("loop-readings", "loop-readings.py", [
        ("left", "First copy", str),
        ("right", "Other copy", str),
        ("neighbors", "Neighbors", str),
        ("pair", "Letters", str),
        ("places", "Compared", str),
        ("forward", "Forward", str),
        ("reverse", "Reverse", str),
        ("count", "Differences", str),
        ("percent", "Percent", str),
        ("examples", "Line and word", str),
    ], None),
    "loop-shuffle": ("loop-shuffle", "loop-shuffle.py", [
        ("first", "First copy", str),
        ("second", "Second copy", str),
        ("split", "Kept apart", str),
        ("n", "Different", str),
        ("seen", "Within pairs", str),
        ("average", "Mixed average", str),
        ("low", "Least", str),
        ("high", "Most", str),
        ("fixed", "In fixed groups", str),
        ("hits", "At least as many", str),
        ("all", "All arrangements", str),
        ("share", "Fraction", str),
    ], None),
    "first-gaps": ("first-gaps", "first-gaps.py", [
        ("line", "Line", str),
        ("image", "Yale image", str),
        ("left", "View starts at", str),
        ("top", "Down from top", str),
        ("word", "First word", str),
        ("next", "Next word", str),
        ("afters", "After s", str),
        ("aftero", "After o", str),
        ("afterl", "After l", str),
        ("end", "After word", str),
    ], None),
    "loop-same": ("loop-same", "loop-same.py", [
        ("neighbors", "Neighbors", str),
        ("pair", "Pair", str),
        ("original", "Start in ZL", str),
        ("sites", "Places", str),
        ("it", "IT differs", str),
        ("rf", "RF differs", str),
        ("shared", "Both differ", str),
        ("average", "Mixed average", str),
        ("high", "As many in 10,000", str),
        ("cases", "Line, word, letter", str),
    ], None),
    "gap-blind": ("gap-blind", "gap-blind.py", [
        ("hand", "Hand", str),
        ("pair", "Signs", str),
        ("line", "Line with space", str),
        ("word", "First word", str),
        ("place", "After sign", str),
        ("gap", "Space", str),
        ("other", "Other line", str),
        ("joined", "Joined word", str),
        ("pos", "Inside after sign", str),
        ("inner", "Inner gap", str),
        ("diff", "Difference", str),
    ], None),
    "loop-blind": ("loop-blind", "loop-blind.py", [
        ("group", "Group", str),
        ("line", "Line", str),
        ("word", "Word number", str),
        ("position", "Letter number", str),
        ("spelling", "ZL spelling", str),
        ("zl", "ZL letter", str),
        ("others", "IT and RF", str),
        ("x", "From left", str),
        ("y", "From top", str),
        ("call", "First look", str),
        ("again", "Second look", str),
    ], None),
    "gap-middle": ("gap-middle", "gap-middle.py", [
        ("match", "Match", str),
        ("hand", "Hand", str),
        ("kind", "Signs", str),
        ("view", "View", str),
        ("line", "Line", str),
        ("place", "Word number", str),
        ("word", "Word", str),
        ("after", "After sign", str),
        ("x", "From left", str),
        ("y", "From top", str),
        ("actual", "Readers", str),
        ("gap", "Pixels", str),
        ("guess", "My call", str),
        ("right", "Right", str),
    ], None),
    "gap-doubt": ("gap-doubt", "gap-doubt.py", [
        ("n", "View", str),
        ("pair", "Signs", str),
        ("line", "Line", str),
        ("pos", "Word number", str),
        ("word", "ZL reading", str),
        ("place", "After letter", str),
        ("x", "From left", str),
        ("y", "From top", str),
        ("gap", "Pixels", str),
        ("call", "My call", str),
        ("it", "Takahashi", str),
        ("rf", "Reference", str),
    ], None),
    "gap-pages": ("gap-pages", "gap-pages.py", [
        ("copy", "Reading", str),
        ("omit", "Page left out", str),
        ("n", "Compared", str),
        ("seen", "Right", str),
        ("spaces", "Always space", str),
        ("joined", "Always join", str),
        ("other", "Other gaps on page", str),
        ("free", "Can affect score", str),
        ("mean", "Mixed average", str),
        ("hits", "As many", str),
        ("trials", "Arrangements", str),
    ], None),
    "loop-prefix": ("loop-prefix", "loop-prefix.py", [
        ("pair", "Pair", str),
        ("neighbors", "Neighbors", str),
        ("reader", "Differs", str),
        ("letter", "ZL letter", str),
        ("prefix", "After o or qo", str),
        ("hits", "Changes there", str),
        ("rest", "Elsewhere", str),
        ("other", "Changes elsewhere", str),
        ("free", "Movable changes", str),
        ("expected", "Mixed average", str),
        ("high", "Fraction as high", str),
    ], None),
    "first-across": ("first-across", "first-across.py", [
        ("text", "Text", str),
        ("book", "Gaps or book", str),
        ("direction", "Direction", str),
        ("match", "First sign fixed", str),
        ("eligible", "Shared starts", str),
        ("used", "Starts with a choice", str),
        ("actual", "Average score", str),
        ("expected", "Mixed average", str),
        ("extra", "Extra points", str),
        ("high", "As high in 1,000", str),
    ], None),
    "first-cuts": ("first-cuts", "first-cuts.py", [
        ("text", "Text", str),
        ("run", "Book or draw", str),
        ("method", "Where to cut", str),
        ("first", "Cuts in first words", str),
        ("other", "Other cuts", str),
        ("before", "Long before", str),
        ("old", "Always first before", str),
        ("after", "Long after", str),
        ("new", "Always first after", str),
        ("change", "Change in count", str),
    ], None),
    "first-two": ("first-two", "first-two.py", [
        ("text", "Text", str),
        ("book", "Gaps or book", str),
        ("direction", "Direction", str),
        ("last", "Last sign fixed", str),
        ("position", "Position", str),
        ("eligible", "Shared positions", str),
        ("used", "With a choice", str),
        ("actual", "Score", str),
        ("expected", "Mixed average", str),
        ("extra", "Extra points", str),
        ("high", "As high in 1,000", str),
    ], None),
    "first-choice": ("first-choice", "first-choice.py", [
        ("text", "Text", str),
        ("book", "Gaps or book", str),
        ("direction", "Direction", str),
        ("kept", "Kept", str),
        ("lost", "Dropped", str),
        ("score", "Score kept", str),
        ("one", "Average with one fixed", str),
        ("two", "Average with two fixed", str),
        ("wide", "Extra with one", str),
        ("narrow", "Extra with two", str),
        ("dropped", "Extra on dropped", str),
        ("original", "Extra on all", str),
    ], None),
    "first-loss": ("first-loss", "first-loss.py", [
        ("text", "Text", str),
        ("run", "Book or draw", str),
        ("cuts", "Where cut", str),
        ("original", "Original", str),
        ("same", "Still qualify", str),
        ("inner", "Now inside", str),
        ("few", "Too few", str),
        ("many", "Too many", str),
        ("one", "One page only", str),
        ("added", "New words", str),
        ("final", "Final count", str),
    ], None),
    "first-pool": ("first-pool", "first-pool.py", [
        ("text", "Text", str),
        ("book", "Gaps or book", str),
        ("direction", "Direction", str),
        ("lost", "Dropped", str),
        ("same", "Just one spelling", str),
        ("all", "All come first", str),
        ("tied", "Same score", str),
        ("other", "On another page", str),
        ("spelling", "Different spelling", str),
        ("usable", "Different score", str),
        ("extra", "Extra points", str),
    ], None),
    "first-minimum": ("first-minimum", "first-minimum.py", [
        ("text", "Text", str),
        ("version", "Gaps or book", str),
        ("low", "Minimum uses", str),
        ("eligible", "Eligible", str),
        ("first", "Always first", str),
        ("percent", "Percent", str),
        ("spellings", "Spellings", str),
    ], None),
    "joins-both": ("joins-both", "joins-both.py", [
        ("text", "Text", str),
        ("hand", "Hand", str),
        ("section", "Section", str),
        ("letter", "Letter", str),
        ("starts", "Openings", str),
        ("used", "Trades", str),
        ("whole", "Whole", str),
        ("mean", "Whole average", str),
        ("high", "As many whole", str),
        ("short", "Short", str),
        ("avg", "Short average", str),
        ("tail", "As many short", str),
        ("both", "Both", str),
    ], None),
    "joins-margin": ("joins-margin", "joins-margin.py", [
        ("letter", "Letter", str),
        ("form", "Form", str),
        ("omit", "Section left out", str),
        ("usable", "Openings", str),
        ("seen", "Found", str),
        ("expected", "Average", str),
        ("extra", "Extra", str),
        ("rate", "Extra per 100", str),
        ("books", "Fakes used", str),
        ("above", "As many extra", str),
        ("normalized", "As many per 100", str),
    ], None),
    "joins-plants": ("joins-plants", "joins-plants.py", [
        ("text", "Text", str),
        ("mode", "Lines", str),
        ("sign", "Letter", str),
        ("eligible", "Possible trades", str),
        ("least", "Fewest kept", str),
        ("most", "Most kept", str),
        ("hits", "Middle count", str),
        ("low", "Least extra", str),
        ("middle", "Middle extra", str),
        ("high", "Most extra", str),
        ("positive", "Above average", str),
    ], None),
    "joins-fresh": ("joins-fresh", "joins-fresh.py", [
        ("text", "Book", str),
        ("section", "Pages", str),
        ("letter", "Letter", str),
        ("used", "Tried", str),
        ("found", "Found", str),
        ("average", "Trade average", str),
        ("extra", "Extra", str),
        ("rate", "Extra per 100", str),
        ("middle", "Middle extra on plants", str),
    ], None),
    "joins-stick": ("joins-stick", "joins-stick.py", [
        ("book", "Book", str),
        ("chance", "Chance in 100", str),
        ("sign", "Letter", str),
        ("chosen", "Picked", str),
        ("extra", "Middle extra", str),
        ("rate", "Middle extra per 100", str),
    ], None),
    "joins-cost": ("joins-cost", "joins-cost.py", [
        ("book", "Book", str),
        ("chance", "Chance in 100", str),
        ("sign", "Letter", str),
        ("meets", "Met both counts", str),
        ("total", "Starts", str),
        ("short", "Shorter", str),
        ("whole", "Whole", str),
        ("types", "Spellings", str),
        ("srate", "Shorter %", str),
        ("wrate", "Whole %", str),
        ("trate", "Spellings per 100", str),
    ], None),
    "joins-partner": ("joins-partner", "joins-partner.py", [
        ("book", "Book", str),
        ("chance", "Chance in 100", str),
        ("match", "How paired", str),
        ("scope", "Starts", str),
        ("sign", "Letter", str),
        ("total", "Total", str),
        ("used", "Tried", str),
        ("pairs", "Pairs", str),
        ("here", "Own page", str),
        ("there", "Other page", str),
        ("extra", "Extra", str),
        ("rate", "Extra per 100", str),
    ], None),
    "joins-fair": ("joins-fair", "joins-fair.py", [
        ("book", "Book", str),
        ("chance", "Chance in 100", str),
        ("scope", "Starts", str),
        ("sign", "Letter", str),
        ("mode", "Other pages", str),
        ("total", "Total", str),
        ("used", "Tried", str),
        ("pairs", "Pairs", str),
        ("here", "Here", str),
        ("there", "There", str),
        ("rate", "Extra per 100", str),
        ("least", "Lowest with one out", str),
        ("most", "Highest with one out", str),
    ], None),
    "joins-exchange": ("joins-exchange", "joins-exchange.py", [
        ("book", "Book", str),
        ("chance", "Chance in 100", str),
        ("sign", "Letter", str),
        ("mode", "Spare word on", str),
        ("pages", "Pages", str),
        ("lines", "Lines", str),
        ("pairs", "Pairs", str),
        ("original", "Original", str),
        ("swapped", "Swapped", str),
        ("more", "Original wins", str),
        ("same", "Ties", str),
        ("fewer", "Swap wins", str),
        ("rate", "Extra per 100 starts", str),
    ], None),
    "joins-once": ("joins-once", "joins-once.py", [
        ("book", "Book", str),
        ("chance", "Chance in 100", str),
        ("sign", "Letter", str),
        ("grouped", "Trade groups", str),
        ("pages", "Pages", str),
        ("starts", "Starts", str),
        ("variable", "Can change", str),
        ("observed", "Found", str),
        ("expected", "Average", str),
        ("extra", "Extra", str),
        ("rate", "Extra per 100", str),
        ("high", "As high in 10,000", str),
    ], None),
    "star-spaces": ("star-spaces", "star-spaces.py", [
        ("page", "Page", str), ("line", "First line", int), ("zl", "Zandbergen and Landini", str),
        ("it", "Takahashi", str), ("comparison", "First 18 words", str),
        ("lines", "Lines checked", int), ("full", "Whole lines match without spaces", str)], None),
    "star-same": ("star-same", "star-same.py", [
        ("sample", "What has to match", str), ("text", "Typed copy", str),
        ("paragraphs", "Paragraphs", int), ("pairs", "Comparisons", int),
        ("points", "Points", str), ("percent", "Right (%)", str),
        ("low", "Lowest mix (%)", str), ("mean", "Average mix (%)", str), ("high", "Highest mix (%)", str)], None),
    "star-pieces": ("star-pieces", "star-pieces.py", [
        ("text", "Text", str), ("paragraphs", "Paragraphs", int), ("part", "Where I started", str),
        ("attempt", "Try", int), ("pairs", "Comparisons", int), ("points", "Points", str),
        ("percent", "Right (%)", str), ("low", "Lowest mix (%)", str),
        ("mean", "Average mix (%)", str), ("high", "Highest mix (%)", str)], None),
    "recipe-pieces": ("recipe-pieces", "recipe-pieces.py", [
        ("file", "Graz file", str), ("entries", "Entries", int), ("part", "Where I started", str),
        ("pairs", "Comparisons", int), ("points", "Points", str), ("percent", "Right (%)", str),
        ("low", "Lowest mix (%)", str), ("mean", "Average mix (%)", str), ("high", "Highest mix (%)", str)], None),
    "recipe-size": ("recipe-size", "recipe-size.py", [
        ("target", "Short file", str), ("book", "Longer file", str), ("pages", "Pages used", int),
        ("draws", "Samples", int), ("close", "Close samples", int),
        ("nearest", "Closest count of pairs", int), ("low", "Scored as low", int),
        ("fake", "As low after mixing", int), ("percent", "As low before mixing (%)", str),
        ("lowest", "Lowest score before mixing (%)", str)], None),
    "recipe-lines": ("recipe-lines", "recipe-lines.py", [
        ("book", "Graz file", str), ("entries", "Entries", int), ("pages", "Pages", int),
        ("version", "Heading", str), ("skip", "First line left out", str),
        ("pairs", "Comparisons", int), ("points", "Points", str), ("percent", "Right (%)", str),
        ("low", "Lowest mix (%)", str), ("mean", "Average mix (%)", str), ("high", "Highest mix (%)", str)], None),
    "omit-line": ("omit-line", "omit-line.py", [
        ("text", "Text", str), ("paragraphs", "Paragraphs", int), ("omitted", "Line left out", str),
        ("trial", "Try", int), ("pairs", "Comparisons", int), ("points", "Points", str),
        ("percent", "Right (%)", str)], None),
    "usual-line": ("usual-line", "usual-line.py", [
        ("text", "Text", str), ("mix", "Words moved", str), ("trial", "Try", int),
        ("pairs", "Comparisons", int), ("points", "Points", str), ("percent", "Right (%)", str)], None),
    "paragraph-order": ("paragraph-order", "paragraph-order.py", [
        ("text", "Text", str), ("trial", "Original or try", str),
        ("pairs", "Comparisons", int), ("order", "Points using the pair", str),
        ("position", "Points using the usual line", str),
        ("gap", "Extra points per 100 using the pair", str)], None),
    "food-order": ("food-order", "note-food-order.py", [
        ("book", "Graz file", str), ("entry", "Entry", int), ("first", "First food", str),
        ("next", "Second food", str), ("same", "Same order elsewhere", int),
        ("reverse", "Reverse order elsewhere", int), ("pair", "Pair score", str),
        ("common", "More common first", str), ("early", "Usually earlier", str),
        ("random", "Random list", int)], None),
    "other-foods": ("other-foods", "note-other-foods.py", [
        ("book", "Graz file", str), ("own", "Right entry", int), ("other", "Other entry", int),
        ("heading", "In the heading", str), ("first", "Left in the right entry", str),
        ("second", "Left in the other entry", str), ("points", "Points", str)], None),
    "food-copies": ("food-copies", "note-other-foods.py", [
        ("trial", "Try", int), ("mix", "Random words", str),
        ("word", "Copy a food", str), ("line", "Copy a line", str)], None),
    "note-foods": ("note-foods", "note-foods.py", [
        ("trial", "Book order or try", str), ("nutfish", "Nuts then fish", int),
        ("both", "All four foods", int), ("score", "Right heading (%)", str),
        ("fake", "After copying one food (%)", str)], None),
    "note-so-nim": ("note-so-nim", "note-so-nim.py", [
        ("opening", "Opening", str), ("total", "With that opening", int),
        ("so", "Then take with that opening", int), ("others", "Other openings", int),
        ("other_so", "Then take with other openings", int),
        ("low", "Fewest with both after mixing", int),
        ("high", "Most with both after mixing", int)], None),
    "note-initials": ("note-initials", "note-initials.py", [
        ("pair", "First letters", str), ("files", "Files checked", int),
        ("found", "Files with both spellings", int), ("hits", "Pairs", int),
        ("low", "Fewest after mixing", int), ("high", "Most after mixing", int),
        ("copy", "Pairs with new signs", int)], None),
    "note-initial-words": ("note-initial-words", "note-initials.py", [
        ("file", "File", str), ("pair", "First letters", str),
        ("entry", "Dictionary entry", str), ("first", "One spelling", str),
        ("second", "Other spelling", str)], None),
    "note-one-cure": ("note-one-cure", "note-one-cure.py", [
        ("source", "Collection", str), ("files", "Files", int),
        ("term", "Word", str), ("balsam", "Possible spellings of balsam", int),
        ("other", "Matches for the other word", int), ("pairs", "Pairs within 20 words", int),
        ("mixed", "Pairs in 100 shuffles", int)], None),
    "plant-neighbors": ("plant-neighbors", "plant-neighbors.py", [
        ("book", "Book", str), ("eligible", "Pairs I could check", int),
        ("shared", "Shared a neighbor", int), ("expected", "Average after trading partners", str),
        ("lead", "Difference in percentage points", str)], None),
    "note-neighbors": ("note-neighbors", "note-neighbors.py", [
        ("group", "Pairs", str), ("same", "Same entry", int),
        ("hits", "Of those, shared a neighbor", int), ("different", "Different entries", int),
        ("matches", "Of those, shared a neighbor too", int),
        ("low", "Fewest for the same entry after mixing", int),
        ("high", "Most after mixing", int)], None),
    "plant-middles": ("plant-middles", "plant-middles.py", [
        ("text", "Book", str), ("pages", "Pages or chapters", int),
        ("shared", "Words at both ends", int), ("own", "Also in the middle", int),
        ("elsewhere", "Average with other middles", str),
        ("extra", "Difference as a share of the words at both ends (%)", str)], None),
    "plant-gaps": ("plant-gaps", "plant-endings.py", [
        ("text", "Book", str), ("before", "Lead before copying (points)", str),
        ("after", "Lead from the two averages after copying (points)", str),
        ("lead", "First group ahead by 11.9 or more", int), ("either", "Either group ahead by 11.9 or more", int),
        ("both", "Both scores reached", int), ("firstLead", "Copy in first group only, ahead by 11.9 or more", int),
        ("firstBoth", "Copy in first group only, both scores reached", int),
        ("example", "First try that reached both when only the first group copied", str)], None),
    "plant-endings": ("plant-endings", "plant-endings.py", [
        ("text", "Book", str), ("pages", "Pages or chapters", int), ("original", "Original (%)", str),
        ("mixed", "Half the words mixed (%)", str), ("low", "Lowest after mixing (%)", str),
        ("high", "Highest after mixing (%)", str), ("copied", "One word copied on every page (%)", str),
        ("third", "One word copied on about a third of the pages (%)", str)], None),
    "own-words": ("own-words", "own-words.py", [("text", "Text", str), ("pages", "Pages or chapters", int), ("words to a page", "Words to a page", int), ("pages with a word of their own (%)", "Have a word of their own (%)", int), ("same, words in random order (%)", "With the words mixed up (%)", int), ("top of the random range (%)", "Highest you’d expect with the words mixed up (%)", int), ("own words", "How many words like that", int), ("among the first ten words (%)", "In the first ten words of the page (%)", int), ("expected (%)", "In the first ten if the order didn’t matter (%)", int)], None),
    "doubling-sign": ("doubling-sign", "doubling-sign.py", [("text", "Text", str), ("sign", "Sign", str), ("times", "Times it’s used", int), ("share of all signs (%)", "Share of all the letters (%)", float), ("starts a word (%)", "Starts a word (%)", float), ("follows itself (%)", "Follows itself (%)", float), ("stands second (%)", "Comes second in a word (%)", float), ("ends a word (%)", "Ends a word (%)", float), ("kinds of letter before it", "How many kinds of letter come before it", float), ("acts like a doubling sign", "Acts like a doubling sign", str)], None),
    "note-first-line": ("note-first-line", "note-first-line.py", [("word of the line", "Which word of the line", str), ("spelling", "The spelling", str), ("in the Middle High German dictionary", "In the dictionary of southern German of the time", str), ("what it means there", "What the dictionary says it means, in German", str), ("in the Middle Low German dictionary", "In the dictionary of northern German of the time", str), ("messages that give this spelling near the last page", "Forum posts and list messages that give this spelling near the last page", str), ("first to write it", "First to write it", str), ("when", "When", str), ("where", "Where", str)], None),
    "verse-syllables": ("verse-syllables", "verse-syllables.py", [("text", "Text", str), ("kind", "Kind", str), ("what counts as a word", "What counts as a word", str), ("line breaks", "Line breaks counted", str), ("link inside a line", "Link inside a line", str), ("link across the line break", "Link across the line break", str), ("how much is left (%)", "How much is left (%)", str), ("letters to a word", "Letters to a word", str), ("different words that make up half the text", "Different words that make up half the text", str), ("words to a line", "Words to a line", str)], None),
    "line-front-off": ("line-front-off", "line-front-off.py", [("book", "Text", str), ("part", "Which pages", str), ("pairs of words inside a line", "Pairs of words inside a line", str), ("link inside a line (bits)", "Link inside a line (bits)", str), ("line breaks", "Line breaks", str), ("link across the break (bits)", "Link across the break (bits)", str), ("openers that are a word with a letter on the front", "Openers that are a word with a letter on the front", str), ("link across the break with that letter off (bits)", "Link across the break with that letter taken off (bits)", str), ("breaks where the opener is a word seen inside lines", "Breaks where the opener is a word seen inside lines", str), ("link across those breaks (bits)", "Link across those breaks (bits)", str), ("line openers changed, first lines of paragraphs too", "Line openers changed", str), ("different words as written", "Different words as written", str), ("different words with the letter off", "Different words with the letter off", str), ("words written once as written", "Words written once, as written", str), ("words written once with the letter off", "Words written once, with the letter off", str), ("openers counted for the next column", "Openers counted for the next column", str), ("link between the added letter and its word's first letter (bits)", "Link between the added letter and its word’s first letter (bits)", str), ("link between a word's first and second letters inside lines (bits)", "Link between a word’s first and second letters inside lines (bits)", str)], None),
    "line-ch": ("line-ch", "line-ch.py", [("book", "Text", str), ("part", "Which pages", str), ("lines", "Lines", str), ("open with ch or sh", "Open with ch or sh", str), ("as many as inside words would give", "As many as inside words would give", str), ("missing", "Missing", str), ("open with a letter and then ch or sh", "Open with a letter and then ch or sh", str), ("as many of those as inside words would give", "As many of those as inside words would give", str), ("extra", "Extra", str), ("extra as a share of the missing (%)", "Extra as a share of the missing (%)", str), ("the letter in front", "The letter in front, and how often", str)], None),
    "page-by-page": ("page-by-page", "page-by-page.py", [("book", "Book", str), ("pages", "Pages", str), ("pages with 60 pairs or more", "Pages with 60 pairs or more", str), ("middle score", "Middle score", str), ("pages scoring under 2", "Pages scoring under 2", str), ("share under 2 (%)", "Share under 2 (%)", str), ("pages scoring under 0", "Pages scoring under 0", str), ("lowest score", "Lowest score", str), ("pages with 200 pairs or more", "Pages with 200 pairs or more", str), ("of those, scoring under 2", "Of those, scoring under 2", str)], None),
    "page-by-page-pages": ("page-by-page-pages", "page-by-page.py", [("typed copy", "Typed copy", str), ("page", "Page", str), ("way of writing", "Way of writing", str), ("scribe", "Scribe", str), ("what is drawn", "What is drawn", str), ("pairs", "Pairs", str), ("link over dealt-out (bits)", "Link over dealt-out (bits)", str), ("score", "Score", str)], None),
    "two-alphabets": ("two-alphabets", "two-alphabets.py", [("what", "What", str), ("looked for", "Looked for", str), ("had to stand near", "Had to stand near", str), ("messages and posts found", "Messages and posts found", str), ("oldest", "Oldest", str), ("who", "Who", str), ("where", "Where", str)], None),
    "line-column": ("line-column", "line-column.py", [("book", "Text", str), ("part", "Which pages", str), ("paragraphs", "Paragraphs of five lines or more", str), ("letters in a run", "Letters in a run", str), ("runs", "Runs", str), ("different runs", "Different runs", str), ("fewest in 200 made-up columns", "Fewest in 200 made-up columns", str), ("most in 200 made-up columns", "Most in 200 made-up columns", str), ("runs seen twice or more (%)", "Runs seen twice or more (%)", str), ("the same in made-up columns (%)", "The same in made-up columns (%)", str), ("the most in 200 made-up columns (%)", "The most in 200 made-up columns (%)", str)], None),
    "line-second": ("line-second", "line-second.py", [("book", "Text", str), ("part", "Which pages", str), ("paragraphs", "Paragraphs of four lines or more", str), ("line of the paragraph", "Line of the paragraph", str), ("lines", "Lines", str), ("opens with p (%)", "Opens with p (%)", str), ("opens with t (%)", "Opens with t (%)", str), ("opens with k (%)", "Opens with k (%)", str), ("opens with f (%)", "Opens with f (%)", str), ("opens with d (%)", "Opens with d (%)", str), ("opens with q (%)", "Opens with q (%)", str), ("opens with o (%)", "Opens with o (%)", str), ("opens with y (%)", "Opens with y (%)", str), ("opens with s (%)", "Opens with s (%)", str), ("line 2 against lines 3 on", "Line 2 against lines 3 on (0 to 1)", str), ("the same with lines 2 on mixed", "The same with lines 2 on in mixed-up order", str), ("the most in 300 mixes", "The most in 300 mix-ups", str)], None),
    "line-openers": ("line-openers", "line-openers.py", [("book", "Text", str), ("part", "Which pages", str), ("pairs of lines", "Pairs of lines", str), ("two lines in a row open with the same word", "Two lines in a row open with the same word", str), ("the same with the lines mixed", "The same with the lines mixed", str), ("opening gap", "Opening gap", str), ("opening gap by luck", "Opening gap for a word picked at random", str), ("closing gap", "Closing gap", str), ("closing gap by luck", "Closing gap for a word picked at random", str), ("openers written only once", "Openers written only once", str), ("middle words written only once", "Middle words written only once", str), ("openers never seen inside a line", "Openers never seen inside a line", str), ("of those, a word once the first letter is off", "Of those, a word once the first letter is taken off", str), ("the same for middle words written once", "The same for middle words written once", str)], None),
    "line-rhyme": ("line-rhyme", "line-rhyme.py", [("book", "Text", str), ("pages", "Which pages", str), ("pairs of lines next to each other", "Pairs of lines next to each other", str), ("same ending, different word (%)", "Same last two letters, different word (%)", str), ("the same with the page's lines in random order (%)", "The same with the page’s lines in mixed-up order (%)", str), ("times as many", "Real order against mixed-up order", str), ("lines two apart: same ending (%)", "Lines two apart with the same ending (%)", str), ("lines two apart, random order (%)", "Lines two apart, mixed-up order (%)", str), ("two apart: times as many", "Two apart: real order against mixed-up order", str)], None),
    "note-hand-survey": ("scribes/note-hand-survey", "hand-survey.py", [("book", "Book (cpg is Heidelberg, Cod. Pal. germ.)", str), ("place", "Where the catalog puts it", str), ("date", "When", str), ("spelling (dialect)", "Kind of German", str), ("page looked at", "Page I looked at", str), ("l", "l: flag, loop or plain", str), ("b", "b: flag, loop or plain", str), ("last s", "Last s of a word: an 8 or another shape", str), ("d", "d: open curl or closed loop", str), ("h", "h: tail below the line or plain", str), ("letters apart", "Letters stand apart", str), ("verdict", "What I thought", str), ("who named it", "Who named it first", str), ("looked", "When I looked", str)], None),
    "read-words": ("read-words", "read-words.py", [("read as", "Read as", str), ("book", "Book", str), ("rule tried", "Rule tried", str), ("words learned on", "Words it learned on", str), ("words kept back", "Words kept back", str), ("reads, pages kept back", "How much the unseen pages read like the language (above 0 means they do)", str), ("right, kept back", "Share it read right on the unseen pages", str), ("reads if read right", "The score a perfect reading would get", str), ("the start of the pages kept back, as read", "The start of the unseen pages, as the program read them", str), ("what it really says", "What they really say", str)], None),
    "read-short": ("read-short", "read-words.py", [("read as", "Read as", str), ("book", "Book", str), ("rule tried", "Rule tried", str), ("words learned on", "Words it learned on", str), ("words kept back", "Words kept back", str), ("reads, pages kept back", "How much the unseen pages read like the language (above 0 means they do)", str), ("right, kept back", "Share it read right on the unseen pages", str), ("reads if read right", "The score a perfect reading would get", str), ("the start of the pages kept back, as read", "The start of the unseen pages, as the program read them", str), ("what it really says", "What they really say", str)], None),
    "read-hidden-two": ("read-hidden-two", "read-hidden.py", [("read as", "Read as", str), ("book", "Book", str), ("rule tried", "Rule tried", str), ("pages", "Pages", str), ("pieces learned on", "Letters it learned on", str), ("pieces kept back", "Letters kept back", str),
        ("reads, learning pages", "How well the learning pages read", str), ("reads, pages kept back", "How well the pages kept back read", str), ("letters right, kept back", "Share of letters right on the pages kept back", str), ("kept-back pieces seen before", "Share of kept-back letters it could read", str),
        ("first 150 letters read on the pages kept back", "First 150 letters it read on the pages kept back", str), ("what they really say", "What they really say", str)], None),
    "read-hidden": ("read-hidden", "read-hidden.py", [("read as", "Read as", str), ("book", "Book", str), ("rule tried", "Rule tried", str), ("pages", "Pages", str), ("pieces learned on", "Words it learned on", str), ("pieces kept back", "Words kept back", str), ("different pieces", "Different words", str),
        ("reads, learning pages", "How well the learning pages read", str), ("reads, pages kept back", "How well the pages kept back read", str), ("letters right, kept back", "Share of letters right on the pages kept back", str), ("kept-back pieces seen before", "Share of kept-back words it had seen", str),
        ("first 150 letters read on the pages kept back", "First 150 letters it read on the pages kept back", str), ("what they really say", "What they really say", str)], None),
    "redrawn-rare": ("redrawn-rare", "redrawn-rare.py", [("typed copy", "Typed copy", str), ("jar page", "Page with jars", str), ("plant page", "Plant page", str), ("how sure the pair is", "How alike the drawings are said to be", str), ("rare words on the jar page", "Rare words on the page with jars", str), ("rare words both have", "Rare words both pages have", str), ("which", "Which", str), ("the same with every other plant page: middle", "The same with every other plant page: the middle one", str), ("most", "The most", str), ("plant pages with as many or more (%)", "Plant pages with as many or more (%)", str)], None),
    "particles": ("particles", "particles.py", [("book", "Book", str), ("pages", "Pages", str), ("which words", "Which words", str), ("lines of three words or more", "Lines of three words or more", str), ("share of all words (%)", "Their share of all words (%)", str), ("lines with one of them (%)", "Lines with one of them (%)", str), ("after dealing out: middle (%)", "After dealing the words out at random: the middle (%)", str), ("low (%)", "Low (%)", str), ("high (%)", "High (%)", str), ("the real share is", "The real share is", str)], None),
    "plant-ranges": ("plants/ranges", "evidence.py", [("page", "Page", str), ("plant", "Plant", str), ("how sure", "How sure the name is", str), ("range in Kew's words", "Range, in Kew’s words", str), ("native in", "Native in", str), ("not native in", "Not native in", str), ("source", "Where I read it", str)], None),
    "a-or-ee": ("a-or-ee", "a-or-ee.py", [("typed copy", "Typed copy", str), ("pages", "Pages", str), ("what", "What is counted", str), ("letter or stroke that comes next", "Letter or stroke that comes next", str), ("after a", "After a", str), ("after ee", "After ee", str), ("share after a (%)", "Share after a (%)", str), ("share after ee (%)", "Share after ee (%)", str)], None),
    "line-fill": ("line-fill", "line-fill.py", [("book", "Book", str), ("pages", "Pages", str), ("place", "Place in the line", str), ("pairs", "Pairs of words", str), ("pairs that join into a known word (%)", "Pairs that join into a known word (%)", str), ("mean length of the second word, in signs", "Mean length of the second word, in letters", str)], None),
    "two-back-langs": ("two-back-langs", "two-back-langs.py", [("kind", "Kind", str), ("text", "Text", str), ("words", "Words", str), ("first_letter", "First letter of the next word", dec), ("first_two_letters", "Its first two letters", dec)], None),
    "words-sort": ("words-sort", "words-sort.py", [("text", "Text", plain), ("score", "How much the groups help, in bits a word", dec), ("spread", "How much that moves between fifths of the pages", dec), ("found", "Share of the hidden letters found, over luck", str)], None),
    "hidden-parts": ("hidden-parts", "hidden-parts.py", [("kind", "Kind", str), ("text", "Text", str), ("habits", "Letter habits it was held to", str), ("score", "How much the letters help, in bits a part", dec), ("found", "Share of the hidden letters found", str)], None),
    "parts-search": ("parts-search", "parts-search.py", [("way", "Way of writing copied", str), ("search", "Search", str), ("learning_pages", "Score on the pages it learned from", str), ("pages_kept_back", "Score on pages kept back", str), ("found", "Share of the hidden letters found", str)], None),
    "part-codes": ("part-codes", "part-codes.py", [("way", "Way of writing copied", str), ("text", "Text", str), ("choices", "Beginnings and endings for each letter", str), ("touching", "Link between the touching letters", str), ("inside", "How much a letter gives away the next one in the word (%)", str), ("far", "Link between the far letters", str), ("different", "Different words in 12,000", str), ("once", "Used once (%)", str)], None),
    "line-scramble": ("line-scramble", "line-scramble.py", [("text", "Text", str), ("order", "Order of the letters", str), ("inside", "How much a letter gives away the next one in the word (%)", str), ("across", "The same across a space (%)", str), ("letter_comes_back", "Longer words where a letter comes back (%)", str), ("one_order", "Longer words that fit one alphabet order (%)", str)], None),
    "firth-parts": ("firth-parts", "firth-parts.py", [("text", "Text", plain), ("words", "Words", str), ("fit", "Share of words that fit the list", str), ("joins", "Spaces with a fitting word on both sides", str), ("inside", "Link inside a word", str), ("across", "Link across a space", str)], None),
    "code-race": ("piece-codes-race", "piece-codes.py", [("kind", "What the words stood for", lambda v: {"no message": "nothing", "letters": "one letter each", "letters, jumbled": "one letter each, letters jumbled first", "letter pairs": "two letters each", "syllables": "a syllable each"}[v]), ("setting", "Best settings, 1st to 3rd", str), ("books", "Books written", str), ("odd", "Distance on the pages I tuned on", str), ("even", "Distance on the other pages", str), ("Latin", "Latin", str), ("Italian", "Italian", str), ("German", "German", str), ("pairs", "Repeated word pairs", str)], None),
    "code-race-other": ("piece-codes-other-texts", "piece-codes.py", [("kind", "What the words stood for", lambda v: {"no message": "nothing", "letters": "one letter each", "letters, jumbled": "one letter each, letters jumbled first", "letter pairs": "two letters each", "syllables": "a syllable each"}[v]), ("setting", "Best settings, 1st to 3rd", str), ("books", "Books written", str), ("odd", "Distance on the pages I tuned on", str), ("even", "Distance on the other pages", str), ("latin-macer", "Latin herbal", str), ("french-menagier", "French household book", str), ("czech-dalimil", "Czech chronicle (too short for pairs and syllables)", str), ("pairs", "Repeated word pairs", str)], None),
    "our-copies": ("evidence/our-copies", "host-copies.py", [("what", "What it is", str), ("name", "Our copy", lambda v: f"https://ryanallen.com/voynich/data/copies/{v}.zip"), ("address", "The original", str), ("who", "Who made it", str), ("license", "What the owner allows", str), ("got", "When I downloaded it", str)], None),
    "our-copies-files": ("evidence/our-copies-files", "none", [("name", "Copy", str), ("file", "File", str), ("bytes", "Bytes", str), ("sha256", "SHA-256", str)], None),
    "page-copies": ("evidence/page-copies", "page-copies.py", [("address", "The original", str), ("copy", "My copy", lambda v: f"https://ryanallen.com/voynich/{v}"), ("day", "Day I downloaded it, year first", str), ("book", "Book", str), ("library", "Library", str), ("license", "What the library allows", lambda v: "public domain" if "mark/1.0" in v else "public domain (CC0)" if "zero/1.0" in v else "not for commercial use, so not copied" if "-nc" in v.lower() else "in copyright, so not copied" if "InC" in v else v), ("sha256", "SHA-256", str)], None),
    "saved-copies": ("evidence/saved-copies", "saved-copies.py", [("address", "The link", str), ("copy", "Saved copy", str), ("day", "Day it was saved, year first", str), ("pages", "Pages here that link to it", str), ("state", "What happened", lambda v: {"saved": "saved", "none": "no copy yet", "refused": "couldn’t be saved"}.get(v, "not looked up yet"))], None),
    "books-searched": ("evidence/books-searched", "none", [("book", "Book or collection", str), ("written", "Written", str), ("how_much", "How much of it", str), ("how", "How", str), ("voynich_words", "Words from the Voynich", str), ("what_else", "What else was in it", str)], None),
    "next-letter": ("magic-words", "magic-words.py", [("text", "Text", lambda v: v.replace("Magic words, both books", "Made-up holy names, both books").replace("Currier A", "first way").replace("Currier B", "second way").replace(" (development pages)", "")), ("words", "Words at a time", str), ("guessed_right", "Next letter guessed right (%)", str), ("different_words", "Share of words that are different", str), ("length", "Letters in a word", str), ("near_repeats", "Look-alikes side by side (%)", str), ("by_chance", "The same by luck (%)", str)], None),
    "plant-abc": ("plant-abc", "plant-abc.py", [("book", "Book", str), ("word", "Which word", str), ("what", "What has to match", str), ("leaves", "Leaves or pairs", str), ("same", "How many match", str), ("luck", "Same by luck", str), ("p", "How often luck does as well", str)], None),
    "star-openers": ("star-openers", "star-openers.py", [("text", "Text", str), ("word", "Which word of the paragraph", str), ("pairs", "Pairs", str), ("same", "How many match", str), ("luck", "How many match when mixed up", str), ("times_luck", "Times as many as when mixed up", str), ("p", "How often luck does as well", str)], None),
    "star-openers-where": ("star-openers-where", "star-openers-where.py", [("copy", "Typed copy", str), ("where", "Where the two paragraphs are", str), ("pairs", "Pairs", str), ("same", "Share that match", str), ("luck", "Share that match when mixed up", str), ("p", "How often luck does as well", str)], None),
    "copy-or-subject": ("copy-or-subject", "copy-or-subject.py", [("text", "Text", str), ("pairs", "Neighboring paragraphs", str), ("same_word", "Same word, next door against far apart", str), ("same_range", "Range for the same word", str), ("one_off", "One letter off, next door against far apart", str), ("one_off_range", "Range for one letter off", str), ("one_off_per_same", "One letter off for each same word", str), ("per_same_range", "Range for the ratio", str)], None),
    "nearness-without-top": ("nearness-without-top", "nearness-without-top.py", [("text", "Text", str), ("all_words", "All words", str), ("less_5", "Without its top 5 words", str), ("less_10", "Without its top 10", str), ("less_20", "Without its top 20", str), ("lowest_page_out", "Lowest with one page left out", str)], None),
    "shared-star-words": ("shared-star-words", "shared-star-words.py", [("text", "Text", str), ("word", "Word", str), ("pairs", "Pairs next door", str), ("expected", "Pairs its count on far pages would give", str), ("pages", "Pages with a pair", str), ("where", "Pages with the most pairs", str)], None),
    "final-check-near": ("final-check-near-plan", "final-check-near.py", [("copy", "Typed copy", str), ("measured", "What I measure", str), ("must_be", "What it has to be", str), ("because", "Why", str), ("fakes", "Fakes", str), ("working_pages", "Pages I already use", str), ("passes", "How many of those pass", str)], None),
    "near-fake": ("near-fake", "near-fake.py", [("text", "Text", str), ("books", "Books", str), ("all_words", "Same word next door against far apart", str), ("less_5", "Without its top 5 words", str), ("less_10", "Without its top 10", str), ("less_20", "Without its top 20", str), ("one_off_per_same", "One letter off for each same word", str), ("miss_odd", "How far off on my rules, odd leaves", str), ("miss_even", "How far off, even leaves", str)], None),
    "goat-milk-worms": ("evidence/goat-milk-worms", "none", [("book", "Book", str), ("written", "Written", str), ("leaf", "Leaf", str), ("page", "The page", str), ("word", "How it’s spelled", str), ("cure", "The cure", str)], None),
    "plant-order": ("plant-order", "plant-order.py", [("pages", "Pages", str), ("how_many", "How many pages", str), ("book", "Plant book", lambda v: {"macer": "Macer, Latin verse", "alchemical-herbal": "Alchemical Herbal, Latin", "erbario": "Erbario, Italian", "circa instans, French": "Circa instans, French", "Megenberg, German": "Konrad of Megenberg, German"}.get(v, v)), ("stretch", "Pages in a row", str), ("best", "Best match (1 is perfect)", str), ("luck", "Best match with the pages in random order", str), ("p", "How often luck does as well", str)], None),
    "note-dialect": ("anchors/note-dialect", "note-dialect.py", [("word", "Word and page", str), *((c, c.capitalize() if c != "Bohemia" and c != "Franconia" else c, lambda v: v.replace("/", " of ")) for c in ("southwest", "southeast", "Franconia", "west middle", "east middle", "Bohemia"))], None),
    "native-language": ("scribes/native-language", "native-language.py", [("text", "Text", copy), ("scribe", "Writer", str), ("words", "Words", str), ("nearest", "Closest language: samples", lambda v: v.replace(":", ": ")), ("far", "How far off it still is", str), ("gap_to_second", "Second place is this many times farther", str)], None),
    "hands": ("scribes/clusters", "scribes.py", [("page", "Page", str), ("k2", "Two groups", str), ("k5", "Five groups", str), ("k12", "Twelve groups", str), ("davis", "Davis's five", str), ("currier_hand", "Currier's hands", str)], None),
    "ink-strokes": ("strokes/ink", "strokes.py", [("group", "Book", lambda v: v.replace("Currier A", "first way").replace("Currier B", "second way")), ("page", "Page", str), ("pitch_per_xh", "Letter size setting", str), ("strokes", "Strokes", str), *((c, c.capitalize() + " (%)", pct) for c in ("c-curve", "reversed curve", "arch", "cup", "loop", "minim", "flat straight"))], None),
    "tall-letters": ("strokes/gallows", "strokes.py", [("currier", "Pages", lambda v: {"A": "written the first way", "B": "written the second way"}.get(v, v)), ("pages", "Which half", str), ("pair", "Pair", lambda v: v.replace("~", " and ")), ("n_a", "Times the first came up", str), ("n_b", "Times the second came up", str), ("r", "How alike what follows is (1 is the same)", str)], lambda q: "~" in q["pair"]),
    "fingerprints": ("fingerprints/fingerprint-ranking", "fingerprint.py", [("voynich", "Part of the Voynich", lambda v: v.replace(" (EVA)", "").replace("currier A", "pages written the first way").replace("currier B", "pages written the second way").replace("all four blocks", "all of it").replace("hand ", "writer ").replace("Currier's units", "another way to type it")), ("rank", "Place", str), ("text", "Text", lambda v: v.replace("shuffled", "mixed up")), ("language", "Language", str), ("distance", "How far away (lower is closer)", str)], None),
}


# Headings and names as the tools write them, said so a reader landing on the table knows what each is (the owner, 24 December 2026: nothing cryptic)
HEAD = {
    "After dealing the words out at random: the middle (%)": "After I mixed up each page’s words 200 times: the middle result (%)", "Low (%)": "The low end of 95 in 100 of those (%)", "High (%)": "The high end (%)",
    "The real share is": "Where the real book falls", "What the order of words adds": "How much the score drops when words trade places",
    "Across a space": "Score from one word to the next", "Across a space, with words traded on their page": "The same score after words trade places on their page",
    "Share of the hidden letters found, over luck": "Share of the hidden letters found, beyond what guessing gets", "sh wins": "Does a q word follow the sh word more often?",
    "First two letters about the next word’s first letter, last two letters known": "How much a word’s first two letters tell about the next word’s first letter, once its last two letters are known",
    "About its first two letters": "The same, about the next word’s first two letters", "The whole word about the next word’s first letter": "How much the whole word tells about the next word’s first letter",
    "First two letters about the next word’s first letter, last three letters known": "The first number again, once the last three letters are known",
    "First letter about first letter, last two letters known": "How much a word’s first letter tells about the next word’s first letter, once its last two letters are known",
    "Of that, from pairs that start the same": "How much of that comes from two words that start the same", "From pairs that start differently": "How much comes from two words that start differently",
    "What that pair adds": "How much of the number comes from that pair", "What is left without it": "What is left without that pair",
    "How much that moves from one trade to the next": "How much that score changes from one round of trading to the next",
    "The same, one word further on": "The same for a word and the word two after it", "The same, over the end of a line": "The same for the last word of a line and the first word of the next line",
    "Right by luck": "How often a random guess is right", "Highest far link by luck": "The highest far link I got with the words in random order",
    "The other writes those less than chance too": "The other scribe also writes those less often than they’d come up with the words in random order",
    "Taking turns, over luck, %": "How much more often they take turns than the same letters in random order (%)",
    "How often luck gives that gap": "How often a gap that big comes up when there’s no real difference", "The same by luck (%)": "The same with the letters in random order (%)",
    "How often luck does as well": "How often a random order does as well", "Highest by luck": "The highest I got with the words in random order",
    "First letter, over a line end": "First letter of the next word, from the last word of a line to the first word of the next line",
    "The same with every other plant page: the middle one": "Rare words shared with other plant pages: the middle result", "The most": "The most shared with any other plant page",
}
CLEAR = [
    (r"^scribe_seed(\d+)$", r"quimqu's fake \1"),
    (r"^(German|Latin|Italian) letter alike jumbled$", r"A \1 Bible hidden one letter to a word, with its letters jumbled first so it says nothing"),
    (r"^(German|Latin|Italian) letter alike$", r"A \1 Bible hidden one letter to a word"),
    (r"^(German|Latin|Italian) letter$", r"A \1 Bible hidden one letter to a word, with favorite words used more often"),
    (r"^(German|Latin|Italian), (\d+) choices", r"A \1 Bible hidden two letters to a word, \2 choices for each letter"),
    (r"^hidden (German|Latin|Italian)", r"a hidden \1 Bible"),
    (r"^(German|Latin|Italian) hidden a word for a word, 1 way$", r"A \1 Bible with every word swapped for a made-up word"),
    (r"^(German|Latin|Italian) hidden a word for a word, 1 way, jumbled$", r"A \1 Bible with its words in random order, then every word swapped for a made-up word, so it says nothing"),
    (r"^(German|Latin|Italian) shortened \(novowel\), (\d) signs? a letter", r"A \1 Bible with the vowels left out of each word, \2 for each letter"),
    (r"^(German|Latin|Italian) shortened \(cut\), (\d) signs? a letter", r"A \1 Bible with each long word cut to its first three letters and its last, \2 for each letter"),
    (r"^(German|Latin|Italian) shortened \(cappelli\), (\d) signs? a letter", r"A \1 Bible written with the scribes’ short forms, \2 for each letter"),
    (r", 1 for each letter", ", one sign for each letter"), (r", 2 for each letter", ", two signs for each letter"),
    (r"^a word for a word, one way to write each$", "every word stands for one word"), (r"^shortened writing: novowel$", "shortened: vowels left out"),
    (r"^shortened writing: cut$", "shortened: first three letters and the last"), (r"^shortened writing: cappelli$", "shortened: the scribes’ short forms"),
    (r", jumbled\b", ", with its letters jumbled first so it says nothing"),
    (r"^(?:back|full) (\d+)\b.*$", r"new fake \1 that fits each word to the last two letters of the word before"),
    (r"^plain (\d+)\b.*$", r"new fake \1, written the usual way"),
    (r"^deep (\d+)\b.*$", r"new fake \1 that fits the first four letters of each word to the word before"),
    (r"^first (\d+)$", r"new fake \1 that fits each word to the first letter of the word before"),
    (r"^first(?:2|two) (\d+)$", r"new fake \1 that fits each word to the first letter of the word before, unless the two start alike"),
    (r"\bthe first sign\b", "the first letter"), (r"\blast two signs\b", "last two letters"),
    (r"^all (\d+) pairs: sh wins (\d+), ties (\d+), odds of that many wins by luck ([\d.e-]+)$", r"All \1 pairs together. A q word follows the sh word more often in \2 of them and just as often in \3. If sh made no difference, a count that lopsided would come up \4 of the time"),
    (r"^inside$", "inside that range"), (r"^below$", "below that range"), (r"^above$", "above that range"),
    (r"^its own ten commonest$", "its own ten most common words"), (r"^Claus Anders's ten$", "Claus Anders’s ten words"),
]


def clear(s):
    s = str(s)
    for pat, to in CLEAR:
        s = re.sub(pat, to, s)
    return s


def saved(name):
    f, _, cols, keep = SAVED[name]
    headings = [HEAD.get(label, label) for _, label, _ in cols]
    if len(set(headings)) != len(cols):
        raise ValueError(f"Duplicate column heading in {name}: {headings}")
    save(name, [{HEAD.get(label, label): clear(say(q[c])) if q[c] not in ("", None) else "" for c, label, say in cols} for g in f.split("+") if (ROOT / (f"{g}.tsv" if "/" in g else f"meaning/{g}.tsv")).exists() for q in rows(ROOT / (f"{g}.tsv" if "/" in g else f"meaning/{g}.tsv")) if keep is None or keep(q)])


def code():
    to = OUT / "code"
    to.mkdir(parents=True, exist_ok=True)
    need, todo = set(), [*CODE.values(), *(v[1] for v in SAVED.values()), "evidence.py", "plant-greens.py", "more-texts.py", "meaning.py"]
    while todo:  # a program and the programs it uses
        n = todo.pop()
        if n in need or not (ROOT / "tools" / n).exists():
            continue
        need.add(n)
        t = (ROOT / "tools" / n).read_text(encoding="utf-8")
        todo += [m + ".py" for m in re.findall(r"import_module\(\"([\w-]+)\"\)", t)]
        for line in re.findall(r"(?m)^\s*import ([^#\n]+)", t):
            todo += [w.split()[0] + ".py" for w in re.split(r"[,;]", line) if w.split()]
    for n in need:
        (to / n).write_bytes((ROOT / "tools" / n).read_bytes().replace(b"\r\n", b"\n"))
    print("code", len(need), "programs")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    make = {"line-texts": line_texts, "all-texts": all_texts, "first-words": first_words, "q-words": q_words, "q-texts": q_texts, "repeats": repeats, "positions": positions, "strokes": strokes, "sheet-words": sheet_words,
            **{n: lambda n=n: saved(n) for n in SAVED}}
    for n in sys.argv[2:] or make:
        make[n]()
    code()
