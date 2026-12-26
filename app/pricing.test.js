import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { judge, validate, whatIf, logPredict } from "./src/pricing.js";

const m = JSON.parse(readFileSync(new URL("../results/pricing_model.json", import.meta.url)));
const base = { ...m.examples[0], area_sqm:150, bedrooms:3, bathrooms:2, photo_count:7, price:20000000 };
test("every exported example matches Python", () => {
  assert.equal(m.examples.length,24);
  for (const f of m.examples) {
    assert.deepEqual(validate(m,f),[]);
    const result = judge(m,f);
    assert.ok(Math.abs(result.predicted - f.expected) < 1e-5);
    assert.ok(result.low < result.predicted && result.high > result.predicted && result.support > 0);
  }
});
test("regional, joint, integer and categorical bounds", () => {
  for (const patch of [{area_sqm:600},{area_sqm:40,bedrooms:6},{bedrooms:1,bathrooms:4},
    {region:"Yeka",bathrooms:6},{region:"Other"},{photo_count:5.5},{furnishing:"Other"},
    {lister_type:"Other"},{price:Infinity},{price:0},{bedrooms:1.5}]) {
    assert.equal(judge(m,{...base,...patch}),null);
  }
  assert.equal(judge(m,{...base,price:500000}).flag,"outside");
  const scenarios = whatIf(m,{...base,bedrooms:1,bathrooms:3,area_sqm:150});
  assert.ok(!scenarios.some(s => /more bathroom|more floor/.test(s.label)));
});
test("empirical band and review thresholds", () => {
  const p = Math.exp(logPredict(m,base));
  const r = judge(m,{...base,price:p});
  for (const [price,label] of [[p,"within"],[r.high*1.001,"high"],[r.low*.999,"low"],
    [p*Math.exp(3.01*m.regions[base.region].sd),"check"]]) {
    assert.equal(judge(m,{...base,price}).flag,label);
  }
});
