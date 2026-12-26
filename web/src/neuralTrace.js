// The network layout follows engine/network.py. Biases occupy their own slots.
const sensors = ['Tilt', 'Spin', 'Rear hip', 'Front hip', 'Clock sin', 'Clock cos', 'Rear touch', 'Front touch']
const hidden = Array.from({ length: 12 }, (_, i) => 'Hidden ' + (i + 1))
const motors = ['Rear motor', 'Front motor']
export const nodes = [sensors, hidden, motors].flatMap((names, layer) =>
  names.map((name, index) => ({
    name,
    layer,
    x: [0, 50, 100][layer],
    y: names.length === 2 ? 36 + 28 * index : 100 * index / (names.length - 1),
    bias: layer === 0 ? null : (layer === 1 ? 96 : 132) + index,
  }))
)

export const links = Array.from({ length: 120 }, (_, index) =>
  index < 96
    ? { from: Math.floor(index / 12), to: 8 + index % 12, weight: index }
    : { from: 8 + Math.floor((index - 96) / 2), to: 20 + index % 2, weight: index + 12 }
)

// The decision at tick i produced the transition from pose i to pose i+1.
// On the final pose the last applied command remains visible.
export function decisionAt(replay, seconds) {
  if (!Array.isArray(replay?.activations) || !replay.activations.length) return null
  const last = replay.activations.length - 1
  const tick = Math.max(0, Math.min(last, Math.floor(seconds * replay.fps + 1e-9)))
  const values = replay.activations[tick]
  return Array.isArray(values) && values.length === nodes.length && values.every(Number.isFinite)
    ? { tick, values } : null
}
