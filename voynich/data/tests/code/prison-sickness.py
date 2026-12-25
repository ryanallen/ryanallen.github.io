"""Did old German books call a sickness a prison? Every place a prison word stands near a sickness word, in 560 typed texts.

    python -X utf8 voynich/tools/prison-sickness.py          writes meaning/prison-sickness.tsv

The owner, 24 December 2026: maybe the prison in the last page's line is the torment of being sick. Texts: the Reference Corpus of Middle
High German (rem, 1050-1350) and of Early New High German (ref, 1350-1650), searched by the dictionary form each word is tagged with.
Near means 12 words either way.
"""
import pathlib, re, sys
from multiprocessing import Pool
ROOT = pathlib.Path(__file__).resolve().parents[1]
PRISON = re.compile(r"(?i)^(k[ae]rk[aæe]+r\w*|charch\w*|kerkel\w*|ge?v[aeä]n[ck]\w*|gef[aä]ng\w*|gevanc\w*|gevenc\w*)")
SICK = re.compile(r"(?i)(siech|^siuche|^suht|sucht$|krankh|kr[ae]nkheit|^wurm|^fieber|^vieber|^ritte$|^miselsuht|aussatz|^ûzsetz|^gesund|^heilen$|^genesen$|^unsiech|podagra|^pestilen)")


def one(f):
    s = f.read_text(encoding="utf-8")
    W = [(m[1], m[2]) for m in re.finditer(r'<tok_anno[^>]*?utf="([^"]*)"[^>]*>(?:(?!</tok_anno>).)*?<lemma tag="([^"]*)"', s, re.S)] or \
        [(re.search(r'utf="([^"]*)"', m[0])[1], (re.search(r'<lemma tag="([^"]*)"', m[0]) or ["", ""])[1]) for m in re.finditer(r"<tok_anno.*?</tok_anno>", s, re.S)]
    name = next((re.sub(r"\s+", " ", m[1]) for m in [re.search(r"<(?:title|name|text)>([^<]+)<", s)] if m), "")
    P, S, out = [i for i, w in enumerate(W) if PRISON.match(w[1])], [i for i, w in enumerate(W) if SICK.search(w[1])], []
    for i in P:
        near = [k for k in S if abs(k - i) <= 12]
        if near:
            out.append((f.stem, name, W[i][1], " ".join(sorted({W[k][1] for k in near})), " ".join(w[0] for w in W[max(0, i - 18):i + 19])))
    return len(W), len(P), out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    F = sorted((ROOT / "sources/corpora/rem").glob("*.xml")) + sorted((ROOT / "sources/corpora/ref").rglob("*.xml"))
    with Pool(12) as p:
        R = p.map(one, F, chunksize=4)
    rows = [q for r in R for q in r[2]]
    print(len(F), "texts", sum(r[0] for r in R), "words", sum(r[1] for r in R), "prison words", len(rows), "near a sickness word")
    with open(ROOT / "meaning/prison-sickness.tsv", "w", encoding="utf-8", newline="\n") as o:
        o.write("# written by tools/prison-sickness.py\ntext\tname\tprison word\tsickness words\tthe passage\n")
        for q in rows:
            o.write("\t".join(q) + "\n")
            print(" | ".join(q))


if __name__ == "__main__":
    main()
