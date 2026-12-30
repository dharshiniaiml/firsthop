"""Write docs/data.js: the model, demo cases, test results and expected outcomes."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from firsthop.generate import scenario
from firsthop.model import ExitModel
from firsthop.sim import STRATEGIES, Sim



def spreads_far(sc, model):
    """Demo cases are picked for being hard, never for who wins: the money
    reaches 10 or more accounts and no strategy saves nearly all of it."""
    far = len(Sim(sc, "none").run().ledger.first_seen) >= 10
    return far and all(r["secured"] < 0.95 * r["stolen"] for r in
                       (Sim(sc, s, model).run().result() for s in STRATEGIES))


if __name__ == "__main__":
    model, cases = ExitModel.load(), []
    seed = 30000
    while len(cases) < 6:  # the first six that qualify
        seed += 1
        sc = scenario(seed, slot=5)
        if not spreads_far(sc, model):
            continue
        sc["expected"] = {s: Sim(sc, s, model).run().result() for s in STRATEGIES}
        cases.append(sc)
    data = dict(model=json.loads((ROOT / "firsthop/model.json").read_text()), cases=cases,
                results=json.loads((ROOT / "results.json").read_text()))
    (ROOT / "docs/data.js").write_text(
        "const FIRSTHOP_DATA = " + json.dumps(data, separators=(",", ":")) +
        ";\nif (typeof module !== 'undefined') module.exports = FIRSTHOP_DATA;\n")
    for c in cases:
        print(c["seed"], c["fraud"]["amount"], c["report_t"],
              {s: (round(100 * r["secured"] / r["stolen"]), r["innocent_accounts_frozen"])
               for s, r in c["expected"].items()})
