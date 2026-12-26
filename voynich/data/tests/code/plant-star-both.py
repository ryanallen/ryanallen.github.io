"""Compare variation between sheets with and without favoring star endings."""
import importlib

m = importlib.import_module("plant-star-one-sheet")


def favor(js):
    start = "const w=new Writer(T,seed);"
    assert js.count(start)==1
    return js.replace(start,start+" w.p.starEndings=true;")


options = {"Usual":m.m.original,"More":m.m.larger,
           "Endings":favor(m.m.original),"Both":favor(m.m.larger)}


if __name__=="__main__":
    m.save(list(m.rows(range(900000,902400,100),options)),"plant-star-both",options)
