"""Pro-rata tracing of disputed money.

When an account holding both clean and disputed money pays someone, the
disputed share travels in proportion. Two things follow, and tests check both:
  1. Disputed money is conserved: in accounts + on hold + exited = complaint.
  2. The holds for one complaint can never add up to more than the complaint.
"""
EXIT = "EXIT"  # cash withdrawal, crypto or any place a bank hold cannot reach


class Ledger:
    def __init__(self, balances):
        self.balance = dict(balances)
        self.taint = {a: 0.0 for a in balances}
        self.held = {a: 0.0 for a in balances}
        self.first_seen = {}
        self.last_in = {}
        self.exited = 0.0
        self.frozen = set()
        self.watched = set()

    def transfer(self, t, src, dst, amount, disputed=False):
        """Move money. Returns (amount moved, disputed part of it)."""
        if src in self.frozen:
            return 0.0, 0.0
        available = self.balance[src]
        amount = min(amount, available)
        if amount <= 0:
            return 0.0, 0.0
        moved = amount if disputed else self.taint[src] * amount / available
        self.balance[src] = available - amount
        if not disputed:
            self.taint[src] -= moved
        if dst == EXIT:
            self.exited += moved
            return amount, moved
        self.balance[dst] += amount
        self.taint[dst] += moved
        if moved > 0:
            self.first_seen.setdefault(dst, t)
            self.last_in[dst] = t
            if dst in self.watched:
                self.hold(dst)
        return amount, moved

    def hold(self, account):
        """Set aside only the disputed money. The rest stays usable."""
        amount = self.taint[account]
        self.balance[account] -= amount
        self.held[account] += amount
        self.taint[account] = 0.0
        self.watched.add(account)
        return amount

    def freeze(self, account):
        """The blunt option: nothing can leave the account."""
        self.frozen.add(account)
