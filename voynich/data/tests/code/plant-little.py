"""Give words near drawings a second chance only for very short alternatives."""
import importlib

second = importlib.import_module("plant-second")
test = "const change=rule==='Coin'"
assert second.node.count(test)==1
node = second.node.replace(test,"""const change=rule==='Little' ? letters(first).length>2 && letters(alt).length<=2
                 : rule==='Coin'""")


if __name__ == "__main__":
    rules = ["Same","Short","Little"]
    second.save(list(second.rows(rules,range(596000,596016),node)),"plant-little",rules,"Little")
