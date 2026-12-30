"""Train on seeds 0-1499, test on seeds 5000-5499. Writes firsthop/model.json."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from firsthop.generate import scenario
from firsthop.model import DEFAULT_PATH, FEATURES, features
from firsthop.sim import MIN_HOLD, Sim


def rows(seeds):
    X, y = [], []
    for seed in seeds:
        sc = scenario(seed)
        sim = Sim(sc, "none")
        r = random.Random(seed + 10**6)
        for t in sorted(r.uniform(2, 90) for _ in range(6)):
            sim.run(t)
            L = sim.ledger
            for a in [a for a in L.first_seen if L.taint[a] >= MIN_HOLD]:
                x = features(sim.accounts[a]["profile"], L.taint[a], L.balance[a],
                             t - L.last_in[a])
                later = Sim(sc, "none").run(t + 10)
                out = sum(e[4] for e in later.log if e[1] == a and e[0] > t)
                X.append(x)
                y.append(int(out >= 0.5 * L.taint[a]))
    return X, y


if __name__ == "__main__":
    X, y = rows(range(1500))
    Xt, yt = rows(range(5000, 5500))
    sc = StandardScaler().fit(X)
    m = LogisticRegression(max_iter=1000).fit(sc.transform(X), y)
    p = m.predict_proba(sc.transform(Xt))[:, 1]
    metrics = dict(train_rows=len(y), test_rows=len(yt),
                   base_rate=round(sum(yt) / len(yt), 3),
                   auc=round(roc_auc_score(yt, p), 3),
                   brier=round(brier_score_loss(yt, p), 3))
    DEFAULT_PATH.write_text(json.dumps(dict(
        features=FEATURES, mean=sc.mean_.tolist(), scale=sc.scale_.tolist(),
        weights=m.coef_[0].tolist(), bias=float(m.intercept_[0]), metrics=metrics), indent=1))
    print(metrics)
    print(dict(zip(FEATURES, m.coef_[0].round(2))))
