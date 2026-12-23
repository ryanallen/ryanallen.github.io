"""Score the Bible in about 100 languages on the charts of web/site/meaning.html.

Unpack github.com/christos-c/bible-corpus into FOLDER/bible/x, then: python meaning-languages.py FOLDER
Scores go to FOLDER/all.json, and are kept in meaning/languages.tsv. Unspaced Chinese, Japanese and Thai are left out.
Needs numpy 1.23.5 and scikit-learn 1.2.2.
"""
import sys,pathlib,re,unicodedata,json,concurrent.futures as cf
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import meaning as M, filler
S=pathlib.Path(sys.argv[1])
UNSPACED={"Thai","Japanese","Chinese"}
def words(t):
    t=unicodedata.normalize("NFC",t).lower()
    return "".join(c if unicodedata.category(c)[0] in "LM" else " " for c in t).split()
def one(a):
    f,sizes=a; f=pathlib.Path(f)
    try:
        t=f.read_text(encoding="utf-8",errors="replace"); v=re.findall(r"<seg id=.b\.(\w+)\.[^>]*>([^<]*)<",t)
        i=next((i for i,(b,_) in enumerate(v) if b=="MAR"),0)
        ws=words(" ".join(x for _,x in v[i:]))[:sum(sizes)]
        if len(ws)<3000: return f.stem,{"error":"short"}
        pages=M.cut_like(ws,sizes); r={"n":len(ws),**M.run_stats({"Ours - 000":M.as_lines(pages)})["Ours - 000"]}
        lr=M.long_range(pages); r["auto"]=lr["wordlen_autocorr_whole"]; r["pairs"]=lr["repeated_word_pairs"]
        tp=M.topics(pages); r["bits"]=tp and tp["information_bits_per_word"]; r["near"],r["mixed"]=filler.copies(pages)
        return f.stem,r
    except Exception as e: return f.stem,{"error":repr(e)}
if __name__=="__main__":
    sizes=[sum(len(l) for l in ls) for *_,ls in M.voynich_pages()]
    g=S/"all.json"; out={k:v for k,v in json.loads(g.read_text()).items() if k not in UNSPACED} if g.exists() else {}; fs=[(str(f),sizes) for f in sorted((S/"bible"/"x").rglob("*.xml")) if f.stem not in out and f.stem not in UNSPACED]
    with cf.ProcessPoolExecutor(14) as ex:
        for n,r in ex.map(one,fs): out[n]=r; (S/"all.json").write_text(json.dumps(out)); print(n,r.get("error","ok"),flush=True)
    pub=M.published(); rf=M.forest(pub)
    for n,r in out.items():
        if "error" not in r: r["p"]=M.p_madeup(rf,r)
    (S/"all.json").write_text(json.dumps(out))
    C={"words":"n","p_madeup":"p","compression":"compression","repeated_words":"repeated_words","wordlen_autocorr_whole":"auto","repeated_word_pairs":"pairs","information_bits_per_word":"bits","near_copies":"near","shuffled":"mixed"}
    with open(M.OUT/"languages.tsv","w",encoding="utf-8",newline="") as f:
        f.write("# written by tools/meaning-languages.py, from github.com/christos-c/bible-corpus\n"+"\t".join(["text",*C])+"\n")
        for k in sorted(out):
            if "error" not in out[k]: f.write("\t".join([k]+["" if out[k].get(c) is None else f"{out[k][c]:.6g}" for c in C.values()])+"\n")
    print("DONE")
