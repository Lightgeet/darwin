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
