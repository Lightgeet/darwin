import assert from 'node:assert/strict'
import test from 'node:test'
import { drawScene, samplePose } from '../src/scene.js'

const replay = {
  fps: 20, grade: .06,
  frames: [[0, 1.24, 0, -.2, .2, 0, 0], [1, 1.32, .1, .4, .8, 0, 1]],
}

test('scrubbing outside the trial clamps to recorded positions', () => {
  assert.deepEqual(samplePose(replay, -1), replay.frames[0])
  assert.deepEqual(samplePose(replay, .05), replay.frames[1])
  assert.deepEqual(samplePose(replay, 15), replay.frames[1])
})

test('interpolates angles and positions, never fractional contacts', () => {
  const frame = samplePose(replay, .025)
  const expected = [.5, 1.28, .05, .1, .5, 0, 0]
  frame.forEach((value, i) => assert.ok(Math.abs(value - expected[i]) < 1e-12))
})

test('a hidden canvas or an empty run can be skipped', () => {
  drawScene({ clientWidth: 0, clientHeight: 370 }, replay, 0)
  drawScene({ clientWidth: 800, clientHeight: 370 }, {frames: []}, 0)
})

test('draws a slope at device resolution with absolute leg rotations and cached layers', t => {
  const calls = []
  const gradient = { addColorStop() {} }
  const context = new Proxy({}, {
    get: (_, name) => (...args) => {
      calls.push([name, ...args])
      return gradient
    },
  })
  const canvas = { clientWidth: 800, clientHeight: 385, getContext: () => context }
  let layers = 0
  globalThis.window = { devicePixelRatio: 2 }
  globalThis.document = { createElement: () => {
    layers++
    return { getContext: () => context }
  } }
  t.after(() => { delete globalThis.window; delete globalThis.document })
  drawScene(canvas, replay, 0)
  const first = layers
  calls.length = 0
  drawScene(canvas, replay, .05)
  assert.equal(canvas.width, 1600)
  assert.equal(canvas.height, 770)
  assert.equal(layers, first)
  const angles = calls.filter(([op]) => op === 'rotate').map(([,a]) => a)
  assert.equal(angles[0], -Math.atan(.06))
  assert.equal(angles[1] + angles[2], -.4)
  assert.equal(angles[1] + angles[3], -.8)
  const [, x, y] = calls.find(([op]) => op === 'transform')
  assert.equal(y, -.06 * x)
  calls.length = 0
  canvas.clientWidth = 900
  canvas.clientHeight = 300
  drawScene(canvas, replay, .05)
  const labels = calls.filter(([op,,px]) => op === 'fillText' && px >= 0 && px <= 900)
  assert.ok(labels.length > 0 && labels.every(([, , , py]) => py < 296))
})
