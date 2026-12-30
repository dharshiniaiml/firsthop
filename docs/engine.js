/* Browser copy of firsthop/ledger.py, model.py and sim.py.
   tests/parity.test.js checks that it gives the same results as Python. */
(function (root) {
  const EXIT = "EXIT", MIN_HOLD = 500;

  function probability(model, x) {
    let z = model.bias;
    x.forEach((v, i) => { z += model.weights[i] * (v - model.mean[i]) / model.scale[i]; });
    return 1 / (1 + Math.exp(-z));
  }

  class Sim {
    /* choices: for the "manual" strategy, account ids (or null) in the order chosen */
    constructor(scenario, strategy, model, choices = []) {
      Object.assign(this, { s: scenario, strategy, model, choices });
      this.accounts = Object.fromEntries(scenario.accounts.map(a => [a.id, a]));
      this.balance = {}; this.taint = {}; this.held = {};
      scenario.accounts.forEach(a => { this.balance[a.id] = a.balance; this.taint[a.id] = 0; this.held[a.id] = 0; });
      this.firstSeen = new Map(); this.lastIn = {}; this.exited = 0;
      this.frozen = new Set(); this.watched = new Set();
      this.log = []; this.holds = []; this.queue = []; this.seq = 0; this.turn = 0; this.waiting = null;
      const f = scenario.fraud;
      this.push(0, { src: f.src, dst: f.dst, amount: f.amount, disputed: true });
      scenario.background.forEach(b => this.push(b.t, { src: b.src, dst: b.dst, amount: b.amount }));
      for (let t = scenario.report_t; t <= scenario.end_t; t += scenario.slot) this.push(t, { act: true });
    }
    push(t, e) {
      const item = { t, seq: this.seq++, e }, q = this.queue;
      let i = q.length;
      while (i > 0 && q[i - 1].t > t) i--;
      q.splice(i, 0, item);
    }
    run(until = this.s.end_t) {
      while (this.queue.length && this.queue[0].t <= until && this.waiting === null) {
        const { t, e } = this.queue.shift();
        if (e.act) this.act(t); else this.pay(t, e);
      }
      return this;
    }
    pay(t, { src, dst, amount, disputed }) {
      if (this.frozen.has(src)) return;
      const available = this.balance[src];
      amount = Math.min(amount, available);
      if (amount <= 0) return;
      const dirty = disputed ? amount : this.taint[src] * amount / available;
      this.balance[src] = available - amount;
      if (!disputed) this.taint[src] -= dirty;
      if (dst === EXIT) this.exited += dirty;
      else {
        this.balance[dst] += amount; this.taint[dst] += dirty;
        if (dirty > 0) {
          if (!this.firstSeen.has(dst)) this.firstSeen.set(dst, t);
          this.lastIn[dst] = t;
          if (this.watched.has(dst)) this.hold(dst);
        }
      }
      this.log.push({ t, src, dst, amount, dirty });
      if (dst !== EXIT && dirty > 0)
        this.accounts[dst].plan.forEach(l => this.push(t + l.delay, { src: dst, dst: l.to, amount: amount * l.share }));
    }
    hold(a) {
      const amount = this.taint[a];
      this.balance[a] -= amount; this.held[a] += amount; this.taint[a] = 0; this.watched.add(a);
      return amount;
    }
    candidates() { return [...this.firstSeen.keys()].filter(a => this.taint[a] >= MIN_HOLD && !this.frozen.has(a)); }
    score(a, t) {
      const p = this.accounts[a].profile, b = this.balance[a];
      return probability(this.model, [Math.log1p(p.age_days), p.senders_24h, p.forward_ratio, Math.log1p(p.dwell_min),
        p.night_share, b > 0 ? this.taint[a] / b : 0, Math.min(t - this.lastIn[a], 60)]);
    }
    act(t) {
      const c = this.candidates();
      if (!c.length) return;
      const best = key => c.reduce((x, y) => { const a = key(x), b = key(y); return b < a || (b === a && y < x) ? y : x; });
      let pick;
      if (this.strategy === "freeze_in_order") {
        pick = best(a => this.firstSeen.get(a));
        this.holds.push({ t, account: pick, amount: this.taint[pick], full: true });
        this.frozen.add(pick);
        return;
      }
      if (this.strategy === "manual") {
        if (this.turn >= this.choices.length) { this.waiting = t; return; }
        pick = this.choices[this.turn++];
        if (pick === null) return;
      } else if (this.strategy === "largest_first") pick = best(a => -this.taint[a]);
      else if (this.strategy === "firsthop") pick = best(a => -this.taint[a] * this.score(a, t));
      else return;
      this.holds.push({ t, account: pick, amount: this.hold(pick) });
    }
    result() {
      const sum = o => Object.values(o).reduce((x, y) => x + y, 0);
      const frozenTaint = [...this.frozen].reduce((x, a) => x + this.taint[a], 0);
      const innocent = [...this.frozen].filter(a => this.accounts[a].kind !== "mule");
      return {
        stolen: this.s.fraud.amount, secured: sum(this.held) + frozenTaint, exited: this.exited,
        loose: sum(this.taint) - frozenTaint,
        innocent_money_blocked: innocent.reduce((x, a) => x + this.balance[a] - this.taint[a], 0),
        innocent_accounts_frozen: innocent.length,
        disputed_money_held_from_innocent: Object.keys(this.held).filter(a => this.accounts[a].kind !== "mule")
          .reduce((x, a) => x + this.held[a], 0),
      };
    }
  }
  root.FirstHop = { Sim, MIN_HOLD, EXIT };
  if (typeof module !== "undefined") module.exports = root.FirstHop;
})(typeof window !== "undefined" ? window : globalThis);
