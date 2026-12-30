"""Chance that disputed money leaves an account in the next ten minutes.

Logistic regression on purpose: every score can be explained to a bank officer.
"""
import json
import math
from pathlib import Path

FEATURES = ["log_age", "senders_24h", "forward_ratio", "log_dwell",
            "night_share", "taint_share", "minutes_since_in"]
DEFAULT_PATH = Path(__file__).with_name("model.json")


def features(profile, taint, balance, minutes_since_in):
    return [
        math.log1p(profile["age_days"]),
        profile["senders_24h"],
        profile["forward_ratio"],
        math.log1p(profile["dwell_min"]),
        profile["night_share"],
        taint / balance if balance > 0 else 0.0,
        min(minutes_since_in, 60.0),
    ]


class ExitModel:
    def __init__(self, mean, scale, weights, bias):
        self.mean, self.scale = mean, scale
        self.weights, self.bias = weights, bias

    @classmethod
    def load(cls, path=DEFAULT_PATH):
        d = json.loads(Path(path).read_text())
        return cls(d["mean"], d["scale"], d["weights"], d["bias"])

    def contributions(self, x):
        return [w * (v - m) / s for w, v, m, s
                in zip(self.weights, x, self.mean, self.scale)]

    def probability(self, x):
        z = self.bias + sum(self.contributions(x))
        return 1.0 / (1.0 + math.exp(-z))
