import pytest

from firsthop.generate import scenario
from firsthop.ledger import EXIT, Ledger
from firsthop.model import ExitModel
from firsthop.sim import STRATEGIES, Sim

MODEL = ExitModel.load()


def test_shopkeeper_keeps_her_own_money():
    L = Ledger({"victim": 50000, "mule": 0, "shop": 80000})
    L.transfer(0, "victim", "mule", 50000, disputed=True)
    L.transfer(5, "mule", "shop", 2000)
    assert L.hold("shop") == pytest.approx(2000)
    assert L.balance["shop"] == pytest.approx(80000)


def test_mixed_money_travels_in_proportion():
    L = Ledger({"v": 1000, "a": 3000, "b": 0})
    L.transfer(0, "v", "a", 1000, disputed=True)
    L.transfer(1, "a", "b", 2000)
    assert L.taint == pytest.approx({"v": 0, "a": 500, "b": 500})


def test_later_disputed_money_reaching_a_held_account_is_held_too():
    L = Ledger({"v": 1000, "a": 0})
    L.hold("a")
    L.transfer(0, "v", "a", 1000, disputed=True)
    assert L.held["a"] == 1000


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_no_rupee_is_lost_or_invented(strategy):
    for seed in range(40000, 40150):
        sc = scenario(seed)
        sim = Sim(sc, strategy, MODEL)
        for t in (5, 20, 60, 180):
            sim.run(t)
            r = sim.result()
            assert r["secured"] + r["exited"] + r["loose"] == pytest.approx(r["stolen"])
            assert all(sim.ledger.taint[a] <= sim.ledger.balance[a] + 0.01 for a in sim.ledger.taint)
        if strategy != "freeze_in_order":
            assert r["secured"] <= r["stolen"] + 0.01
            assert r["innocent_accounts_frozen"] == 0


def test_frozen_account_cannot_pay():
    L = Ledger({"v": 100, "a": 0})
    L.transfer(0, "v", "a", 100, disputed=True)
    L.freeze("a")
    assert L.transfer(1, "a", EXIT, 100) == (0.0, 0.0)
