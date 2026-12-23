"""The candidate tests' records: candidates, experiments, scorecard and tests, held to the rules of the-candidate-tests.

    python -I voynich/tools/candidates.py --check
    python -I voynich/tools/candidates.py --web
    python -I voynich/tools/candidates.py --self-test

candidates.tsv  one row per candidate version: P (the language or kind of text), E (its units to Voynich signs), T (every
                further operation, in order, or none), its family, source and executable method, and status
                (draft, frozen, retired).
experiments.tsv one row per run, written before it (written_at), the run's time added after (run_at): its candidate and
                version, question, prediction, partition (development or final), controls, seeds, search and budget,
                measurements, tolerances, rejection condition, result and hashes.
scorecard.tsv   one row per candidate version, experiment, stratum and measurement (the sign grid's IDs): observed,
                generated, control, tolerance and verdict (match, fail, untested) with its reason.
tests.tsv       one row per candidate version: its mapping, held-out score, chance score, behavioral compatibility, reading
                recovery, verdict (pass, fail, insufficient) and reason.

--check refuses: a run with no experiment row written before it; a final run of a candidate not frozen; a pass whose
required behaviors are not all scored as matching; a pass on development pages alone; any row naming a candidate that
candidates.tsv does not hold.
"""

import argparse
import csv
import json
import pathlib
import sys
from datetime import datetime

sys.path.append(str(pathlib.Path(__file__).resolve().parent))
ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = {"candidates": ROOT / "candidates" / "candidates.tsv", "experiments": ROOT / "candidates" / "experiments.tsv",
         "scorecard": ROOT / "candidates" / "scorecard.tsv", "tests": ROOT / "candidates" / "tests.tsv"}
COLS = {
    "candidates": ["id", "version", "family", "P", "E", "T", "source", "method", "status"],
    "experiments": ["exp", "candidate", "version", "question", "prediction", "partition", "controls", "seeds", "search",
                    "measurements", "tolerances", "rejection", "written_at", "run_at", "result", "input_hash",
                    "output_hash"],
    "scorecard": ["candidate", "version", "exp", "partition", "stratum", "measurement", "observed", "generated", "control",
                  "tolerance", "verdict", "reason"],
    "tests": ["candidate", "version", "mapping", "heldout_score", "chance_score", "behavior", "recovery", "verdict", "reason"],
}
REQUIRED = ["ENT.h2", "WL.mean", "WL.share", "TYPE.ratio", "REP.adjacent", "LINE.first", "LINE.last", "NEAR.edit1"]
WEB = ROOT / "web" / "site" / "data" / "candidates.json"
READINGS = {"hannig-hebrew": ROOT / "runs" / "hannig-readings-checked.tsv"}


def read_tsv(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")), delimiter="\t"))


def when(s):
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(s.strip(), fmt)
        except ValueError:
            pass
    return None


def check(cands, exps, score, tests):
    bad = []
    ver = {(c["id"], c["version"]): c for c in cands}
    for c in cands:
        if c["status"] not in ("draft", "frozen", "retired"):
            bad.append(f"candidates {c['id']} {c['version']}: status {c['status']!r}")
        for k in ("P", "E", "T"):
            if not c[k].strip():
                bad.append(f"candidates {c['id']} {c['version']}: no {k} (write none for an absent operation)")
    for e in exps:
        key = (e["candidate"], e["version"])
        if key not in ver:
            bad.append(f"experiments {e['exp']}: no candidate {key}")
            continue
        if e["partition"] not in ("development", "final"):
            bad.append(f"experiments {e['exp']}: partition {e['partition']!r}")
        w, r = when(e["written_at"]), when(e["run_at"]) if e["run_at"] else None
        if not w:
            bad.append(f"experiments {e['exp']}: not written before its run (no written_at)")
        elif r and r < w:
            bad.append(f"experiments {e['exp']}: run before it was written")
        if e["partition"] == "final" and ver[key]["status"] != "frozen":
            bad.append(f"experiments {e['exp']}: a final run of a candidate not frozen")
    run = {e["exp"]: e for e in exps}
    for s in score:
        if s["verdict"] == "untested" and not s["exp"]:
            if not s.get("reason"):
                bad.append(f"scorecard: {s['candidate']} {s['measurement']} untested with no reason")
            continue
        if s["exp"] not in run:
            bad.append(f"scorecard: {s['candidate']} {s['measurement']} names no experiment {s['exp']}")
        if s["verdict"] not in ("match", "fail", "untested"):
            bad.append(f"scorecard: {s['candidate']} {s['measurement']}: verdict {s['verdict']!r}")
    verdicts = {(t["candidate"], t["version"]) for t in tests}
    for c in cands:
        if (c["id"], c["version"]) not in verdicts:
            bad.append(f"candidates {c['id']} {c['version']}: no verdict in tests.tsv")
    for t in tests:
        key = (t["candidate"], t["version"])
        if key not in ver:
            bad.append(f"tests: no candidate {key}")
        if t["verdict"] not in ("pass", "fail", "insufficient"):
            bad.append(f"tests {key}: verdict {t['verdict']!r}")
        if not t.get("reason"):
            bad.append(f"tests {key}: a verdict with no reason")
        if t["verdict"] == "pass":
            rows = [s for s in score if (s["candidate"], s["version"]) == key and s["partition"] == "final"]
            if not rows:
                bad.append(f"tests {key}: a pass with no final-page scorecard")
            for m in REQUIRED:
                if not any(s["measurement"] == m and s["verdict"] == "match" for s in rows):
                    bad.append(f"tests {key}: a pass with {m} not scored as matching on the final pages")
    return bad


# ---- the common scorecard: one set of definitions for every candidate's text ----------------------------
# Each text is measured as grid.py measures the Voynich (grid/behavior-definitions.md): Currier's units, sure
# spaces, paragraph lines only. A candidate's value matches when it lies within the tolerance of the Voynich's
# pooled development value; the tolerance is the Voynich's own spread, the gap between its Currier A and B
# pages, never less than a tenth of the pooled value. WL.share is compared whole, as the Jensen-Shannon distance
# of the word-length distributions, against the distance between A's and B's. SLOT.fit (the share of words
# fitting Stolfi's crust-mantle-core order) and NOVEL (the share of word tokens not in the Voynich development
# vocabulary) are reported beside them; NOVEL is judged one way, against the share of the words of every other development page not found on the rest (split-half), plus a tenth.

LEVEL = {**{u: 2 for u in ("t", "k", "p", "f", "cth", "ckh", "cph", "cfh")}, "ch": 1, "sh": 1,
         **{u: 0 for u in ("d", "l", "r", "s", "n", "x", "m", "g", "i", "in", "iin", "iiin", "ir", "iir")}}


def slot_fit(word):
    """Stolfi's word grammar as Zandbergen 2021 gives it (his Table 2): crust, mantle, core and back, each layer
    possibly empty, one core at most; q, o, a, y and e are fillers, a final y crust."""
    import grid
    lv = [LEVEL[u] for u in grid.currier_signs(word) if u in LEVEL]
    if any(u not in LEVEL and u not in "qoaye" for u in grid.currier_signs(word)):
        return False
    if sum(1 for v in lv if v == 2) > 1:
        return False
    peak = lv.index(max(lv)) if lv else 0
    return all(a <= b for a, b in zip(lv[:peak + 1], lv[1:peak + 1])) and all(a >= b for a, b in zip(lv[peak:], lv[peak + 1:]))


def measure(lines, vocab=None):
    """The scorecard's measures of a text in Voynich lines: name -> value; 'WL.dist' the length distribution."""
    import grid
    P = [l for l in lines if l["unit"] == "P" and not l.get("sequence")]
    out = {}
    for m, item, k, n, v in grid.text_measures(P, "currier", False):
        if m == "WL.share":
            out.setdefault("WL.dist", {})[item] = v
        elif m in ("ENT.h2", "WL.mean", "TYPE.ratio"):
            out[m] = v
    om = grid.order_measures(grid.line_words(P, "currier", False))
    for m in ("REP.adjacent", "LINE.first", "LINE.last", "NEAR.edit1"):
        out[m] = om[m][2]
    words = [w for l in P for w in grid.words_of(l["body"], False)]
    out["SLOT.fit"] = sum(map(slot_fit, words)) / max(1, len(words))
    if vocab is not None:
        out["NOVEL"] = sum(1 for w in words if w not in vocab) / max(1, len(words))
    return out


def voynich_reference():
    """The Voynich's development paragraph text measured pooled and by Currier language, and its vocabulary."""
    import grid
    lines = [l for l in grid.read_voynich() if l["unit"] == "P"]
    vocab = {w for l in lines for w in grid.words_of(l["body"], False)}
    ref = {s: measure([l for l in lines if s == "all" or l["currier"] == s], vocab) for s in ("all", "A", "B")}
    pages = sorted({l["page"] for l in lines})
    half = set(pages[0::2])
    other = {w for l in lines if l["page"] not in half for w in grid.words_of(l["body"], False)}
    toks = [w for l in lines if l["page"] in half for w in grid.words_of(l["body"], False)]
    ref["all"]["NOVEL"] = sum(1 for w in toks if w not in other) / max(1, len(toks))
    return ref, vocab, lines


def js(a, b):
    import grid
    return grid.js_distance(a, b)


def judge(name, value, ref):
    """-> (observed, tolerance, verdict) for one measure against the reference."""
    if name in ("WL.share",):
        d = js(value, ref["all"]["WL.dist"])
        tol = max(js(ref["A"]["WL.dist"], ref["B"]["WL.dist"]), 0.02)
        return d, tol, "match" if d <= tol else "fail"
    p = ref["all"][name]
    if name == "NOVEL":
        tol = 0.1 * p
        return value, tol, "match" if value <= p + tol else "fail"
    tol = max(abs(ref["A"][name] - ref["B"][name]), 0.1 * abs(p))
    return value, tol, "match" if abs(value - p) <= tol else "fail"


SCORED = REQUIRED + ["SLOT.fit", "NOVEL"]


def score_rows(cand, ver, exp, lines, ref, vocab, control=None, stratum="development P lines"):
    """Scorecard rows for one text: every required measure and the two reported beside them."""
    m = measure(lines, vocab)
    c = measure(control, vocab) if control else None
    rows = []
    for name in SCORED:
        obs = m["WL.dist"] if name == "WL.share" else m[name]
        val, tol, verdict = judge(name, obs, ref)
        gen = "" if name == "WL.share" else f"{ref['all'][name]:.4f}"
        ctl = ""
        if c:
            ctl = f"{js(c['WL.dist'], ref['all']['WL.dist']):.4f}" if name == "WL.share" else f"{c[name]:.4f}"
        rows.append({"candidate": cand, "version": ver, "exp": exp, "partition": "development", "stratum": stratum,
                     "measurement": name, "observed": f"{val:.4f}", "generated": gen, "control": ctl,
                     "tolerance": f"{tol:.4f}", "verdict": verdict,
                     "reason": ("JS distance of word lengths to the Voynich's" if name == "WL.share" else
                                "the Voynich's pooled value in generated; within its A-B spread")})
    return rows


def append(kind, rows):
    with open(FILES[kind], "a", encoding="utf-8", newline="") as f:
        for r in rows:
            f.write("\t".join(str(r.get(c, "")).replace("\t", " ") for c in COLS[kind]) + "\n")


def finish(exp, **fields):
    """Fill a written experiment row's run_at, result and hashes after its run. Runs finishing at once in parallel
    processes take turns through a lock file, so none writes over another's row."""
    import os
    import time
    lock = FILES["experiments"].with_suffix(".lock")
    for _ in range(600):
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            time.sleep(0.5)
    else:
        raise RuntimeError(f"{lock} held for five minutes")
    try:
        _finish(exp, **fields)
    finally:
        os.close(fd)
        os.remove(lock)


def _finish(exp, **fields):
    lines = FILES["experiments"].read_text(encoding="utf-8").splitlines()
    out = []
    for l in lines:
        p = l.split("\t")
        if not l.startswith("#") and p[0] == exp:
            row = dict(zip(COLS["experiments"], p + [""] * (len(COLS["experiments"]) - len(p))))
            row.update(fields)
            l = "\t".join(str(row[c]).replace("\t", " ") for c in COLS["experiments"])
        out.append(l)
    FILES["experiments"].write_text("\n".join(out) + "\n", encoding="utf-8")


def run_check():
    data = {k: read_tsv(v) for k, v in FILES.items()}
    bad = []
    for k, rows in data.items():
        if FILES[k].exists():
            head = [l for l in FILES[k].read_text(encoding="utf-8").splitlines() if not l.startswith("#")][0].split("\t")
            if head != COLS[k]:
                bad.append(f"{k}.tsv: columns {head} are not {COLS[k]}")
    bad += check(data["candidates"], data["experiments"], data["scorecard"], data["tests"])
    for b in bad:
        print(b)
    print(f"candidates: {len(data['candidates'])} versions, {len(data['experiments'])} experiments, "
          f"{len(data['scorecard'])} scorecard rows, {len(data['tests'])} tests, {len(bad)} faults")
    return 1 if bad else 0


def write_web():
    data = {k: read_tsv(v) for k, v in FILES.items()}
    out = []
    for c in data["candidates"]:
        key = (c["id"], c["version"])
        out.append({**c, "experiments": [e for e in data["experiments"] if (e["candidate"], e["version"]) == key],
                    "scorecard": [s for s in data["scorecard"] if (s["candidate"], s["version"]) == key],
                    "test": next((t for t in data["tests"] if (t["candidate"], t["version"]) == key), None)})
    # A proposed decipherment's own published readings, checked word by word (tools/grids.py --readings).
    readings = {cid: read_tsv(p) for cid, p in READINGS.items() if p.exists()}
    WEB.write_text(json.dumps({"required": REQUIRED, "candidates": out, "readings": readings}, ensure_ascii=False, indent=0) + "\n",
                   encoding="utf-8")
    print(f"web/site/data/candidates.json: {len(out)} candidate versions")
    return 0


def self_test():
    fails = []

    def expect(name, ok):
        if not ok:
            fails.append(name)

    c = {"id": "latin-sub", "version": "1", "family": "language", "P": "Latin", "E": "one sign, one letter", "T": "none",
         "source": "x", "method": "tools/decipher.py", "status": "draft"}
    e = {"exp": "X1", "candidate": "latin-sub", "version": "1", "partition": "development", "written_at": "2026-11-16 14:00",
         "run_at": "2026-11-16 14:05"}
    tv = [{"candidate": "latin-sub", "version": "1", "verdict": "fail", "reason": "x"}]
    expect("a run written before it passes", check([c], [e], [], tv) == [])
    expect("a run with no experiment written before it is a fault", check([c], [dict(e, written_at="")], [], []) != [])
    expect("a run timed before its writing is a fault", check([c], [dict(e, run_at="2026-11-16 13:00")], [], []) != [])
    expect("a final run of a candidate not frozen is a fault", check([c], [dict(e, partition="final")], [], []) != [])
    t = {"candidate": "latin-sub", "version": "1", "verdict": "pass", "reason": "every required behavior matches"}
    rows = [{"candidate": "latin-sub", "version": "1", "exp": "X1", "partition": "final", "measurement": m, "verdict": "match"}
            for m in REQUIRED[:-1]]
    expect("a pass with an unscored required behavior is a fault", check([c], [e], rows, [t]) != [])
    full = rows + [dict(rows[0], measurement=REQUIRED[-1])]
    expect("a pass with every required behavior matching on the final pages passes",
           check([dict(c, status="frozen")], [e], full, [t]) == [])
    expect("an empty T is a fault (none must be written)", check([dict(c, T="")], [], [], []) != [])
    expect("a candidate with no verdict is a fault", any("no verdict" in x for x in check([c], [], [], [])))
    expect("a verdict with no reason is a fault", check([c], [], [], [{"candidate": "latin-sub", "version": "1", "verdict": "fail", "reason": ""}]) != [])
    u = {"candidate": "latin-sub", "version": "1", "exp": "", "measurement": "ENT.h2", "verdict": "untested", "reason": "no table"}
    expect("an untested row needs no experiment but needs its reason", check([c], [], [u], tv) == [] and check([c], [], [dict(u, reason="")], tv) != [])
    expect("Stolfi's order: qokeedy and daiin fit, a core between two mantles' far crusts does not",
           slot_fit("qokeedy") and slot_fit("daiin") and not slot_fit("dkchedkl"))
    ref = {"all": {"WL.mean": 4.5}, "A": {"WL.mean": 4.2}, "B": {"WL.mean": 4.6}}
    expect("a measure within the A-B spread matches and one outside fails",
           judge("WL.mean", 4.8, ref)[2] == "match" and judge("WL.mean", 5.0, ref)[2] == "fail")
    for f in fails:
        print("FAIL", f)
    print(f"self-test: {12 - len(fails)} of 12 passed")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--web", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        return self_test()
    if a.web:
        return write_web()
    if a.check:
        return run_check()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
