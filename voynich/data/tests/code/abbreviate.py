"""Real medieval abbreviation as the system: Latin and Italian written with Cappelli's general rules of scribal
abbreviation and the Tironian notes that stayed in use (sources/cappelli/rules.tsv), each mark one sign, then measured
as the language comparisons measure every text and form.

    python -I voynich/tools/abbreviate.py            add the "cappelli" form's rows to fingerprints/fingerprints.tsv
    python -I voynich/tools/abbreviate.py --check
    python -I voynich/tools/abbreviate.py --self-test
"""

import argparse
import csv
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
RULES = ROOT / "sources" / "cappelli" / "rules.tsv"
CORPORA = ["latin-macer", "latin-alchemical-herbal", "latin-trotula", "latin-naibbe-plain", "italian-ricette", "italian-erbario"]
VOWELS = set("aeiouy")


def rules():
    with open(RULES, encoding="utf-8") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def abbreviate(word, rs=None):
    """A word written with the rules: a whole-word sign, then a start, then an end, then inside contractions and nasal bars."""
    rs = rs or rules()
    w = word.lower()
    for r in rs:
        if r["where"] == "word" and w == r["letters"]:
            return r["sign"]
    head = tail = ""
    for r in rs:
        if r["where"] == "start" and w.startswith(r["letters"]) and len(w) > len(r["letters"]) + 1:
            head, w = r["sign"], w[len(r["letters"]):]
            break
    for r in rs:
        if r["where"] == "end" and w.endswith(r["letters"]) and len(w) > len(r["letters"]):
            w, tail = w[:-len(r["letters"])], r["sign"]
            break
    out, i = "", 0
    inside = [r for r in rs if r["where"] == "inside"]
    while i < len(w):
        for r in inside:
            L = r["letters"]
            nasal = r["kind"] == "nasal bar"
            if w.startswith(L, i) and i > 0 and (not nasal or (i + len(L) < len(w) and w[i + len(L)] not in VOWELS)):
                out += r["sign"]
                i += len(L)
                break
        else:
            out += w[i]
            i += 1
    return head + out + tail


def abbreviated_lines(lines):
    import grid
    rs = rules()
    return [dict(l, body=".".join(abbreviate(w, rs) for w in grid.words_of(l["body"], False))) for l in lines]


def build():
    import fingerprint as fp
    rows = fp.read_rows()
    rows = [r for r in rows if r["form"] != "cappelli"]
    new = []
    for name in CORPORA:
        rec = fp.CORPORA[name]
        lines = abbreviated_lines(fp.cut(fp.read_corpus(name), fp.LENGTH))
        r = fp.numbers(lines, "letters", name not in fp.NO_LINES)
        r.update(fp.perplexities(lines, "letters"))
        r.update({"text": name, "language": rec[0], "kind": rec[3], "form": "cappelli",
                  "note": "written with Cappelli's general rules of abbreviation, each mark one sign (sources/cappelli/rules.tsv)"
                          + ("" if name not in fp.NO_LINES else "; no manuscript lineation, LINE measures left out")})
        new.append(r)
        print(name, "done")
    fp.write_rows(rows + new)
    return new


def check():
    import fingerprint as fp
    faults = []
    rs = rules()
    for r in rs:
        if len(r["sign"]) != 1 and not (len(r["sign"]) == 2 and r["sign"][1] == "̄"):
            faults.append(f"rule {r['rule']}: sign {r['sign']!r} is not one sign")
        if not r["cappelli"]:
            faults.append(f"rule {r['rule']}: no citation")
    have = {r["text"] for r in fp.read_rows() if r["form"] == "cappelli"}
    for c in CORPORA:
        if c not in have:
            faults.append(f"fingerprints.tsv: no cappelli row for {c}")
    return faults


def self_test():
    fails = 0

    def expect(name, ok):
        nonlocal fails
        if not ok:
            fails += 1
            print("FAIL", name)

    rs = rules()
    got = " ".join(abbreviate(w, rs) for w in "et dominus quod propter omnibus contra virtutem est".split())
    expect("a known passage written as a 1400s scribe abbreviates it", got == "⁊ dominꝰ ꝙ ꝓpꝥ omniꝫ ꝯtra virtutē ÷")
    expect("a short word keeps its letters", abbreviate("in", rs) == "in" and abbreviate("ad", rs) == "ad")
    print(f"self-test: {fails} failures")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.check:
        faults = check()
        for f in faults:
            print(f)
        print(f"check: {len(faults)} faults")
        return 1 if faults else 0
    build()
    return 0


if __name__ == "__main__":
    sys.exit(main())
