import assert from 'node:assert/strict'
import test from 'node:test'
import { readFileSync } from 'node:fs'
import { decisionAt, links, nodes } from '../src/neuralTrace.js'

test('all 134 parameters are used exactly once', () => {
  const biases = nodes.filter(n => n.bias !== null).map(n => n.bias)
  const indices = links.map(edge => edge.weight).concat(biases)
  assert.deepEqual(indices.sort((a,b) => a-b), Array.from({length:134}, (_,i) => i))
})

test('the trace follows replay time, holding the last action on the final pose', () => {
  const replay = { fps:20, activations:Array.from({length:300}, () => Array(22).fill(0)) }
  for (const [time, tick] of [[-1,0], [.049,0], [.05,1], [2.15,43], [15,299]]) {
    assert.equal(decisionAt(replay, time).tick, tick)
  }
})

test('legacy and malformed traces return no decision', () => {
  for (const activations of [undefined, [], [[0]], [Array(22).fill(null)]]) {
    assert.equal(decisionAt({fps:20,activations}, 0), null)
  }
})

test('recorded activations match the network shown in the inspector', () => {
  const example = JSON.parse(readFileSync(new URL('../public/example.json', import.meta.url)))
  for (const {genome, replay} of example.rows) {
    assert.equal(replay.activations.length, replay.frames.length-1)
    for (const values of replay.activations) {
      const sums = nodes.map(n => n.bias === null ? 0 : genome[n.bias])
      for (const edge of links) sums[edge.to] += values[edge.from] * genome[edge.weight]
      for (let i=8; i<22; i++) {
        // The log stores values to six decimal places.
        assert.ok(Math.abs(Math.tanh(sums[i]) - values[i]) < .00001)
      }
    }
  }
})
