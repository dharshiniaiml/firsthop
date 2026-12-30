-- PostgreSQL dialect, written for YugabyteDB YSQL as well.
CREATE TABLE IF NOT EXISTS accounts (
    id              TEXT PRIMARY KEY,
    bank            TEXT NOT NULL,
    opening_balance NUMERIC(14,2) NOT NULL CHECK (opening_balance >= 0),
    age_days        INTEGER NOT NULL,
    senders_24h     INTEGER NOT NULL,
    forward_ratio   DOUBLE PRECISION NOT NULL,
    dwell_min       DOUBLE PRECISION NOT NULL,
    night_share     DOUBLE PRECISION NOT NULL
);

CREATE TABLE IF NOT EXISTS transfers (
    id      TEXT PRIMARY KEY,
    at      TIMESTAMPTZ NOT NULL,
    src     TEXT NOT NULL REFERENCES accounts(id),
    dst     TEXT REFERENCES accounts(id),          -- NULL means cash or crypto exit
    amount  NUMERIC(14,2) NOT NULL CHECK (amount > 0)
);
CREATE INDEX IF NOT EXISTS transfers_at ON transfers (at ASC);

CREATE TABLE IF NOT EXISTS complaints (
    id          TEXT PRIMARY KEY,
    transfer_id TEXT NOT NULL UNIQUE REFERENCES transfers(id),
    reported_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS holds (
    complaint_id TEXT NOT NULL REFERENCES complaints(id),
    account_id   TEXT NOT NULL REFERENCES accounts(id),
    at           TIMESTAMPTZ NOT NULL,
    amount       NUMERIC(14,2) NOT NULL CHECK (amount > 0),
    approved_by  TEXT NOT NULL CHECK (length(approved_by) > 0),
    reason       TEXT NOT NULL,
    PRIMARY KEY (complaint_id, account_id, at)
);
