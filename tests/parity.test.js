// Run with: node --test tests/
const test = require("node:test"), assert = require("node:assert");
const { Sim } = require("../docs/engine.js"), data = require("../docs/data.js");

for (const c of data.cases) for (const s of Object.keys(c.expected))
  test(`case ${c.seed}, ${s}: browser matches Python`, () => {
    const got = new Sim(c, s, data.model).run().result();
    for (const k of Object.keys(c.expected[s]))
      assert.ok(Math.abs(got[k] - c.expected[s][k]) < 0.01, `${k}: ${got[k]} vs ${c.expected[s][k]}`);
  });

test("playing FirstHop's own choices by hand gives FirstHop's result", () => {
  const c = data.cases[0], auto = new Sim(c, "firsthop", data.model).run();
  const byHand = new Sim(c, "manual", data.model, auto.holds.map(h => h.account)).run();
  assert.ok(Math.abs(auto.result().secured - byHand.result().secured) < 0.01);
});
