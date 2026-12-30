# FirstHop

**Hold the stolen money, not the shopkeeper's account.**

FirstHop follows a disputed payment as it splits across bank accounts. It tells an officer which account to act on next and exactly how much to hold there. Everyone keeps the use of their own money.

![FirstHop tracing a case](docs/screenshot.png)

Built for CodeBuild 2.0 (Open Innovation). Read the [problem statement](PROBLEM_STATEMENT.md).

## Try it

Download the repository and open `docs/index.html` in a browser. Choose **You decide** to play the officer, then compare your result with FirstHop's.

## How it works

```mermaid
flowchart LR
  A[Victim reports a payment] --> B[Trace the disputed rupees]
  B --> C[Estimate how soon they leave]
  C --> D[Rank accounts by money at risk]
  D --> E[Officer approves a hold]
  E --> B
```

If an account holds ₹3,000 of its own and ₹1,000 of stolen money, a ₹2,000 payment carries ₹500 of the stolen part. This proportional rule keeps every rupee accounted for, so holds can never exceed the complaint.

The model is logistic regression on seven signals, such as how long the account usually keeps money. On held-out simulated data its AUC is 0.844.

## Results

Share of stolen money secured, averaged over 1,000 simulated cases not used in training:

| Minutes per hold | Freeze whole accounts in order | Largest amount first | FirstHop |
|---|---|---|---|
| 1 | 92.4% | 93.4% | 93.7% |
| 3 | 89.3% | 92.0% | 92.7% |
| 5 | 86.8% | 90.9% | 91.9% |
| 10 | 82.8% | 89.3% | 90.6% |

"Largest amount first" uses our tracing and partial holds without the model. Most of the gain comes from those two. The model adds 0.3 to 1.3 points, and the 95% interval stays above zero at every speed. In some single cases the simpler rule wins.

Freezing whole accounts also locked 1.3 to 2.2 innocent accounts per case. Partial holds locked none, though innocent people do have the stolen part itself held, about ₹23,000 per case in total.

## Limits

- All data is invented. We wrote the simulator, including the assumption that an account's past speed hints at its next move.
- Complaints in the simulator arrive within 35 minutes. Real ones often come much later, so real recovery would be far lower.
- Tracing needs banks to share transfer records for the reported payment.
- One complaint is traced at a time. If two complaints meet in one account, the API asks for manual review.
- Proportional tracing is one accounting choice. Investigators or courts may require another.

## Run the code

```bash
pip install -r requirements.txt
python scripts/train.py        # trains the model
python scripts/evaluate.py     # writes results.json
python scripts/export_web.py   # refreshes the demo data
pytest                         # engine tests
node --test tests/             # checks the browser engine against Python
```

For the API, start a database and set two variables:

```bash
docker compose up -d
export DATABASE_URL=postgresql://yugabyte:yugabyte@localhost:5433/yugabyte
export FIRSTHOP_API_KEY=choose-your-own
python scripts/seed_db.py
uvicorn firsthop.api:app
```

| Request | What it does |
|---|---|
| `GET /complaints/C1/plan` | Traces the money and ranks the holds |
| `POST /complaints/C1/holds` | Records a hold approved by a named officer |

Send the key as `X-API-Key`. Holds run in serializable transactions, so two officers cannot hold the same rupee twice. The API tests pass on PostgreSQL 16. The schema is written for YugabyteDB's PostgreSQL-compatible interface, but we have not run it there yet.

## Files

| Path | Contents |
|---|---|
| `firsthop/ledger.py` | Money tracing |
| `firsthop/model.py` | Exit-risk model |
| `firsthop/sim.py`, `generate.py` | Simulator and invented cases |
| `firsthop/service.py`, `api.py` | Database and API |
| `docs/` | Interactive demo |

MIT licence.
