"""Compare the three strategies on 1,000 scenarios the model never saw."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from firsthop.generate import scenario
from firsthop.model import ExitModel
from firsthop.sim import STRATEGIES, Sim

SLOTS = [1, 3, 5, 10]  # minutes the operator needs per hold


def compare(slot, model, seeds):
    res = {s: [] for s in STRATEGIES}
    for seed in seeds:
        sc = scenario(seed, slot)
        for s in STRATEGIES:
            res[s].append(Sim(sc, s, model).run().result())
    out = {}
    for s, rs in res.items():
        n = len(rs)
        out[s] = dict(
            mean_secured_pct=round(100 * sum(r["secured"] / r["stolen"] for r in rs) / n, 1),
            innocent_accounts_frozen_per_case=round(sum(r["innocent_accounts_frozen"] for r in rs) / n, 2),
            innocent_rupees_blocked_per_case=round(sum(r["innocent_money_blocked"] for r in rs) / n),
            disputed_rupees_held_from_innocent_per_case=round(
                sum(r["disputed_money_held_from_innocent"] for r in rs) / n))
    for other in ("largest_first", "freeze_in_order"):  # paired bootstrap
        d = [100 * (a["secured"] - b["secured"]) / a["stolen"]
             for a, b in zip(res["firsthop"], res[other])]
        r = random.Random(1)
        boots = sorted(sum(r.choices(d, k=len(d))) / len(d) for _ in range(2000))
        out["firsthop_minus_" + other] = dict(
            points=round(sum(d) / len(d), 2), ci95=[round(boots[50], 2), round(boots[1949], 2)])
    return out


if __name__ == "__main__":
    model = ExitModel.load()
    out = {"scenarios": 1000, "by_minutes_per_hold": {
        str(s): compare(s, model, range(20000, 21000)) for s in SLOTS}}
    (ROOT / "results.json").write_text(json.dumps(out, indent=1))
    for s, v in out["by_minutes_per_hold"].items():
        print(s, json.dumps(v))
