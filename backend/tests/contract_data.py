import json
from app.contracts.generate import ROOT


def sample(name):
    return json.loads((ROOT/"contracts/examples"/(name+".json")).read_text(encoding="utf-8"))
