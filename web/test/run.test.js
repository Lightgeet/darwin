import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { validRun } from "../src/validate.js";
test("check recorded champions before playback, including old runs", () => {
  const data = JSON.parse(
    readFileSync(new URL("../public/example.json", import.meta.url)),
  );
  assert.ok(validRun(data));
  for (const row of data.rows) {
    assert.equal(row.replay.activations.length + 1, row.replay.frames.length);
    delete row.replay.motion;
    delete row.replay.activations;
    delete row.diversity;
  }
  assert.ok(validRun(data));
  data.rows[1] = { generation: 2 };
  assert.equal(validRun(data), false);
});

test("traction settings and fitness breakdown must agree with saved results", () => {
  const data = JSON.parse(
    readFileSync(new URL("../public/example.json", import.meta.url)),
  );
  data.rows = data.rows.slice(-1);
  const row = data.rows[0];
  row.generation = 1;
  const r = row.replay;
  data.config.slip_weight = 0.5;
  assert.equal(validRun(data), false);
  r.base_score = row.best;
  r.friction = 1.15;
  r.slip_cost = 0.5 * Math.min(r.distance, r.seconds * r.motion.slip_speed);
  r.score = row.best = r.base_score - r.slip_cost;
  assert.ok(validRun(data));
  for (const bad of [
    { slip_weight: 1.5 },
    { friction: 0.75 },
    { friction: null },
  ]) {
    assert.equal(
      validRun({ ...data, config: { ...data.config, ...bad } }),
      false,
    );
  }
  for (const bad of [
    { slip_cost: null },
    { base_score: Infinity },
    { score: r.score + 1 },
    { motion: undefined },
    { motion: { ...r.motion, slip_speed: 0 } },
    { motion: { ...r.motion, slip_speed: -1 } },
  ]) {
    assert.equal(
      validRun({ ...data, rows: [{ ...row, replay: { ...r, ...bad } }] }),
      false,
    );
  }
  r.motion.slip_speed = null;
  r.slip_cost = 0.5 * r.distance;
  r.score = row.best = r.base_score - r.slip_cost;
  assert.ok(validRun(data));
});
