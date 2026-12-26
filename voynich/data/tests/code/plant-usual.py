"""Give just the displayed page a second chance, with the other switches off."""
import importlib

visitor = importlib.import_module("plant-visitor")

if __name__ == "__main__":
    visitor.save(list(visitor.rows(605000,False)),"plant-usual")
