"""Replays a fraud minute by minute while an operator places holds.

The engine has no randomness. A scenario plus a strategy always gives the same
result, which lets the browser demo (docs/engine.js) be checked against it.
"""
import heapq

from .ledger import Ledger
from .model import features

MIN_HOLD = 500.0  # rupees; smaller traces are not worth troubling anyone over
STRATEGIES = ("freeze_in_order", "largest_first", "firsthop")


class Sim:
    def __init__(self, scenario, strategy, model=None):
        self.s, self.strategy, self.model = scenario, strategy, model
        self.accounts = {a["id"]: a for a in scenario["accounts"]}
        self.ledger = Ledger({a["id"]: a["balance"] for a in scenario["accounts"]})
        self.log, self.holds, self.queue, self.seq = [], [], [], 0
        f = scenario["fraud"]
        self._push(0.0, ("pay", f["src"], f["dst"], f["amount"], True))
        for b in scenario["background"]:
            self._push(b["t"], ("pay", b["src"], b["dst"], b["amount"], False))
        t = scenario["report_t"]
        while t <= scenario["end_t"]:
            self._push(t, ("act",))
            t += scenario["slot"]

    def _push(self, t, event):
        heapq.heappush(self.queue, (t, self.seq, event))
        self.seq += 1

    def run(self, until=None):
        until = self.s["end_t"] if until is None else until
        while self.queue and self.queue[0][0] <= until:
            t, _, ev = heapq.heappop(self.queue)
            if ev[0] == "pay":
                self._pay(t, *ev[1:])
            else:
                self._act(t)
        return self

    def _pay(self, t, src, dst, amount, disputed):
        moved, dirty = self.ledger.transfer(t, src, dst, amount, disputed)
        if moved <= 0:
            return
        self.log.append((t, src, dst, moved, dirty))
        plan = self.accounts.get(dst, {}).get("plan")
        if plan and dirty > 0:
            for leg in plan:
                self._push(t + leg["delay"],
                           ("pay", dst, leg["to"], moved * leg["share"], False))

    def candidates(self):
        L = self.ledger
        return [a for a in L.first_seen
                if L.taint[a] >= MIN_HOLD and a not in L.frozen]

    def score(self, account, t):
        L = self.ledger
        x = features(self.accounts[account]["profile"], L.taint[account],
                     L.balance[account], t - L.last_in[account])
        return self.model.probability(x)

    def _act(self, t):
        c = self.candidates()
        if not c:
            return
        L = self.ledger
        if self.strategy == "freeze_in_order":
            pick = min(c, key=lambda a: (L.first_seen[a], a))
            self.holds.append((t, pick, L.taint[pick]))
            L.freeze(pick)
            return
        if self.strategy == "largest_first":
            pick = min(c, key=lambda a: (-L.taint[a], a))
        elif self.strategy == "firsthop":
            pick = min(c, key=lambda a: (-L.taint[a] * self.score(a, t), a))
        else:
            return
        self.holds.append((t, pick, L.hold(pick)))

    def result(self):
        L, kind = self.ledger, {i: a["kind"] for i, a in self.accounts.items()}
        frozen_taint = sum(L.taint[a] for a in L.frozen)
        innocent = [a for a in L.frozen if kind[a] != "mule"]
        return {
            "stolen": self.s["fraud"]["amount"],
            "secured": sum(L.held.values()) + frozen_taint,
            "exited": L.exited,
            "loose": sum(v for a, v in L.taint.items() if a not in L.frozen),
            "innocent_money_blocked": sum(L.balance[a] - L.taint[a] for a in innocent),
            "innocent_accounts_frozen": len(innocent),
            "disputed_money_held_from_innocent": sum(
                v for a, v in L.held.items() if kind[a] != "mule"),
        }
