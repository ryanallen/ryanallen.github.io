"""Try a smaller local preference mixed with the previous page on a sheet."""
from concurrent.futures import ThreadPoolExecutor
import importlib

prior = importlib.import_module("plant-prior")
other = prior.other
rules = ["Page", "Sheet", "Elsewhere"]
begin = prior.node.index("  const original = this.once;")
end = prior.node.index("\n};", begin)
node = prior.node[:begin] + """
  const c = [];
  for(let j=0;j<5;j++) c.push(this.moodWord(...args));
  return this.pick(c, c.map(word => {
    let weight=1;
    if(word!==this.previous) {
      if(this.once.get(word)===1) weight=2;
      if(prior.get(word)===1) weight=4;
    }
    return this.like(word)*weight;
  }));
""" + prior.node[end:]


def rows():
    tables, real, starts = other.long.layout()
    t, w, s = other.warm.subset(tables, "Plants", real, starts)
    pages = [(p[0],p[1]) for p in t["pages"][2:]]
    yield ["Book","-",*prior.assess(w, pages, s)]

    def trial(pair):
        seed, rule = pair
        out = other.warm.generate(t, seed, rule, w, node)
        if seed == 566000 and rule == "Sheet":
            control = node.replace("weight=2;", "weight=1;")
            assert (other.warm.generate(t, seed, rule, w, control)
                    == other.warm.generate(t, seed, rule, w, prior.node))
        return [rule, seed, *prior.assess(out, pages, s)]

    with ThreadPoolExecutor(3) as pool:
        yield from pool.map(trial, [(566000+i, rule) for i in range(24) for rule in rules])


if __name__ == "__main__":
    prior.save(list(rows()), "plant-both", rules, "Sheet")
