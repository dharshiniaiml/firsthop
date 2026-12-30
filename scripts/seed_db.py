"""Load one synthetic case into the database so the API has something to trace."""
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from firsthop.generate import scenario
from firsthop.ledger import EXIT
from firsthop.sim import Sim


def seed_case(conn, seed=30001, now=None):
    now = now or datetime.now(timezone.utc)
    sc = scenario(seed)
    sim = Sim(sc, "none").run(sc["report_t"])
    start = now - timedelta(minutes=sc["report_t"])
    conn.execute((ROOT / "schema.sql").read_text())
    conn.execute("TRUNCATE holds, complaints, transfers, accounts")
    for a in sc["accounts"]:
        p = a["profile"]
        conn.execute("INSERT INTO accounts VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                     (a["id"], a["bank"], a["balance"], p["age_days"], p["senders_24h"],
                      p["forward_ratio"], p["dwell_min"], p["night_share"]))
    for i, (t, src, dst, amount, _) in enumerate(sim.log):
        conn.execute("INSERT INTO transfers VALUES (%s,%s,%s,%s,%s)",
                     (f"T{i:04d}", start + timedelta(minutes=t), src,
                      None if dst == EXIT else dst, round(amount, 2)))
    first = next(i for i, e in enumerate(sim.log) if e[1] == sc["fraud"]["src"])
    conn.execute("INSERT INTO complaints VALUES ('C1', %s, %s)", (f"T{first:04d}", now))
    return sim


if __name__ == "__main__":
    with psycopg.connect(os.environ["DATABASE_URL"], autocommit=True) as c:
        seed_case(c)
    print("Loaded complaint C1.")
