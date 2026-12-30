"""Synthetic fraud scenarios. No real person, account or bank is represented.

Mules and ordinary users overlap on every feature on purpose: some mules look
settled and some honest traders look busy, so the model cannot just memorise.
"""
import random

from .ledger import EXIT

BANKS = ["Bank A", "Bank B", "Bank C", "Bank D", "Bank E"]
SHOPS = ["Kirana store", "Mobile shop", "Tea stall", "Tailor", "Pharmacy",
         "Vegetable seller", "Auto driver", "Tuition teacher", "Printing press"]


def _clip(x, lo, hi):
    return max(lo, min(hi, x))


def _profile(r, mule):
    if mule and r.random() < 0.8:
        return dict(age_days=int(_clip(r.lognormvariate(4.4, 0.9), 5, 4000)),
                    senders_24h=int(_clip(r.gauss(9, 5), 0, 40)),
                    forward_ratio=round(_clip(r.gauss(0.8, 0.16), 0, 1), 2),
                    dwell_min=round(_clip(r.lognormvariate(2.4, 0.9), 1, 3000), 1),
                    night_share=round(_clip(r.gauss(0.3, 0.15), 0, 1), 2))
    return dict(age_days=int(_clip(r.lognormvariate(6.6, 0.9), 5, 6000)),
                senders_24h=int(_clip(r.gauss(7, 6), 0, 40)),
                forward_ratio=round(_clip(r.gauss(0.45, 0.2), 0, 1), 2),
                dwell_min=round(_clip(r.lognormvariate(6.0, 1.2), 1, 9000), 1),
                night_share=round(_clip(r.gauss(0.13, 0.1), 0, 1), 2))


def scenario(seed, slot=3.0):
    r = random.Random(seed)
    amount = float(r.choice([60, 95, 140, 200, 320, 480, 750, 1200]) * 1000)
    accounts, layers = [], []

    def add(kind, label, balance, layer):
        a = dict(id=f"{kind[0].upper()}{len(accounts):02d}", kind=kind, label=label,
                 bank=r.choice(BANKS), layer=layer, balance=float(balance),
                 profile=_profile(r, kind == "mule"), plan=[])
        accounts.append(a)
        return a

    victim = add("victim", "Victim", amount + r.randrange(5, 90) * 1000, 0)
    for depth, n in enumerate([1, r.randint(2, 4), r.randint(4, 7)], start=1):
        layers.append([add("mule", "Account holder", r.randrange(0, 60) * 100, depth)
                       for _ in range(n)])
    shops = [add("shop", r.choice(SHOPS), r.randrange(8, 260) * 1000, 4)
             for _ in range(r.randint(5, 9))]

    for depth, layer in enumerate(layers):
        following = layers[depth + 1] if depth + 1 < len(layers) else []
        for m in layer:
            # An account's past speed is a noisy guide to its next move.
            habit = _clip(m["profile"]["dwell_min"], 2, 90)
            base = habit * r.lognormvariate(0, 0.5)
            left, targets = 1.0, []
            if following:
                targets = r.sample(following, min(len(following), r.randint(2, 3)))
            for s in r.sample(shops, r.randint(1, 2) if depth else r.randint(0, 1)):
                share = round(r.uniform(0.03, 0.14), 3)
                m["plan"].append(dict(to=s["id"], share=share,
                                      delay=round(base * r.uniform(0.5, 1.8), 2)))
                left -= share
            if depth:
                share = round(left * (r.uniform(0.15, 0.5) if following else 0.95), 3)
                m["plan"].append(dict(to=EXIT, share=share,
                                      delay=round(base * r.uniform(0.8, 2.2), 2)))
                left -= share
            for i, to in enumerate(targets):
                m["plan"].append(dict(to=to["id"], share=round(left / len(targets) * 0.98, 3),
                                      delay=round(base * r.uniform(0.7, 1.5), 2)))

    end, background = 180.0, []
    for s in shops:  # ordinary trade carries on around the fraud
        for _ in range(r.randint(1, 4)):
            other = r.choice([x for x in shops if x is not s])
            background.append(dict(t=round(r.uniform(1, end), 2), src=s["id"],
                                   dst=other["id"], amount=float(r.randrange(2, 60) * 100)))
    background.sort(key=lambda b: b["t"])
    return dict(seed=seed, accounts=accounts, background=background, end_t=end,
                report_t=float(r.randint(4, 35)), slot=float(slot),
                fraud=dict(src=victim["id"], dst=layers[0][0]["id"], amount=amount))
