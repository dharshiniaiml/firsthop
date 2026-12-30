"""Builds a hold plan from the database and records officer-approved holds."""
from datetime import datetime

import psycopg
from psycopg.rows import dict_row

from .ledger import EXIT, Ledger
from .model import ExitModel, features
from .sim import MIN_HOLD

MODEL = ExitModel.load()


class Conflict(Exception):
    pass


def _replay(cur, complaint_id, now):
    cur.execute("SELECT c.*, t.at AS stolen_at, t.amount AS stolen FROM complaints c "
                "JOIN transfers t ON t.id = c.transfer_id WHERE c.id = %s", (complaint_id,))
    complaint = cur.fetchone()
    if not complaint:
        raise KeyError(complaint_id)
    cur.execute("SELECT * FROM accounts")
    accounts = {a["id"]: a for a in cur.fetchall()}
    cur.execute("SELECT * FROM transfers WHERE at <= %s", (now,))
    events = [(t["at"], 0, t["id"], t) for t in cur.fetchall()]
    cur.execute("SELECT * FROM holds WHERE complaint_id = %s AND at <= %s", (complaint_id, now))
    events += [(h["at"], 1, h["account_id"], h) for h in cur.fetchall()]

    ledger = Ledger({i: float(a["opening_balance"]) for i, a in accounts.items()})
    for at, is_hold, _, e in sorted(events, key=lambda x: x[:3]):
        if is_hold:
            ledger.hold(e["account_id"])
            ledger.watched.discard(e["account_id"])  # every rupee needs its own approval
        else:
            ledger.transfer(at, e["src"], e["dst"] or EXIT, float(e["amount"]),
                            disputed=e["id"] == complaint["transfer_id"])
    return complaint, accounts, ledger


def _reason(item):
    return (f"₹{item['hold_amount']:,.0f} of the disputed payment was traced here. "
            f"Estimated chance most of it leaves within 10 minutes: {item['exit_chance']:.0%}. "
            f"₹{item['stays_usable']:,.0f} of the balance is not disputed and stays usable.")


def _plan(cur, complaint_id, now):
    complaint, accounts, L = _replay(cur, complaint_id, now)
    items = []
    for a in L.first_seen:
        if L.taint[a] < MIN_HOLD:
            continue
        x = features(accounts[a], L.taint[a], L.balance[a],
                     (now - L.last_in[a]).total_seconds() / 60)
        item = dict(account_id=a, bank=accounts[a]["bank"],
                    hold_amount=int(L.taint[a] * 100) / 100,  # round down, never over-hold
                    stays_usable=round(L.balance[a] - L.taint[a], 2),
                    exit_chance=round(MODEL.probability(x), 4))
        item["reason"] = _reason(item)
        items.append(item)
    items.sort(key=lambda i: (-i["hold_amount"] * i["exit_chance"], i["account_id"]))
    return dict(complaint_id=complaint_id, stolen=float(complaint["stolen"]),
                on_hold=round(sum(L.held.values()), 2), exited=round(L.exited, 2), plan=items)


def plan(conn, complaint_id, now: datetime):
    with conn.transaction(), conn.cursor(row_factory=dict_row) as cur:
        return _plan(cur, complaint_id, now)


def place_hold(conn, complaint_id, account_id, approved_by, now: datetime, retries=5):
    """Trace again inside a serializable transaction, then write the hold.

    Two officers acting at once cannot hold the same rupee twice: one of the
    transactions fails, retries, and finds nothing left to hold.
    """
    conn.isolation_level = psycopg.IsolationLevel.SERIALIZABLE
    for attempt in range(retries):
        try:
            with conn.transaction(), conn.cursor(row_factory=dict_row) as cur:
                current = _plan(cur, complaint_id, now)
                item = next((i for i in current["plan"] if i["account_id"] == account_id), None)
                if not item:
                    raise Conflict("No disputed money above the minimum is in this account now.")
                cur.execute("SELECT 1 FROM holds WHERE account_id = %s AND complaint_id <> %s LIMIT 1",
                            (account_id, complaint_id))
                if cur.fetchone():
                    raise Conflict("Another complaint already has a hold here. Needs manual review.")
                cur.execute("INSERT INTO holds VALUES (%s,%s,%s,%s,%s,%s)",
                            (complaint_id, account_id, now, item["hold_amount"],
                             approved_by, item["reason"]))
                return item
        except (psycopg.errors.SerializationFailure, psycopg.errors.UniqueViolation):
            if attempt == retries - 1:
                raise Conflict("Another officer is updating this case. Try again.")
