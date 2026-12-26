// Rendering only. One frame is x, y, body angle, two absolute leg angles, two contacts.
export function samplePose({ frames, fps }, seconds) {
  const t = Math.max(0, Math.min(frames.length - 1, seconds * fps))
  const index = Math.floor(t)
  const a = frames[index], b = frames[index + 1] || a
  return a.map((value, i) => i >= 5 ? value : value + (b[i] - value) * (t - index))
}

const tau = 2 * Math.PI
const noise = i => {
  const n = Math.sin(i * 521.8 + 34.15) * 12787.932
  return n - Math.floor(n)
}

function rect(c, color, x, y, w, h, r = 0) {
  c.fillStyle = color
  if (!r) return c.fillRect(x, y, w, h)
  c.beginPath()
  c.roundRect(x, y, w, h, r)
  c.fill()
}

function oval(c, color, x, y, w, h = w) {
  c.beginPath()
  c.ellipse(x, y, w, h, 0, 0, tau)
  c.fillStyle = color
  c.fill()
}

function polygon(c, color, ...points) {
  c.beginPath()
  c.moveTo(...points[0])
  for (let i = 1; i < points.length; i++) c.lineTo(...points[i])
  c.closePath()
  c.fillStyle = color
  c.fill()
}

function wash(c, y1, y2, ...colors) {
  const g = c.createLinearGradient(0, y1, 0, y2)
  colors.forEach((color, i) => g.addColorStop(i / (colors.length - 1), color))
  return g
}

function sky(c, w, h) {
  rect(c, wash(c, 0, h * .65, '#80c6ef', '#c7e9ff', '#f9f8e8'), 0, 0, w, h)
  const x = w * .78, y = h * .28
  const glow = c.createRadialGradient(x, y, 0, x, y, h * .39)
  glow.addColorStop(0, '#fffed7')
  glow.addColorStop(.42, '#ffffde66')
  glow.addColorStop(1, '#ffffe100')
  rect(c, glow, 0, 0, w, h)
  oval(c, '#fffef0', x, y, .066 * h)
  for (let i = 0; i < 8; i++) {
    const cx = noise(i) * w, cy = h * (.13 + noise(i + 14) * .3)
    for (let j = 0; j < 6; j++) {
      const k = i * 6 + j
      oval(c, '#ffffff40', cx + (noise(k) - .5) * h * .34, cy + noise(67 + k) * h * .018,
        (.04 + noise(k + 123) * .16) * h, (.002 + noise(k + 31) * .01) * h)
    }
  }
}

function peak(c, x, y, height) {
  c.save()
  c.translate(x, y)
  c.scale(height / 100, height / 100)
  const tip = [0, 0]
  polygon(c, '#8db5d6', [-154, 100], [-71, 49], [-55, 44], [-31, 21], [-21, 19],
    tip, [13, 12], [21, 14], [47, 41], [58, 44], [78, 63], [133, 100])
  polygon(c, '#accfe5', tip, [13, 12], [21, 14], [47, 41], [58, 44], [78, 63],
    [133, 100], [27, 100], [12, 54], [-6, 37])
  polygon(c, '#6b98bf', [-99, 86], [-21, 19], tip, [-23, 39], [-38, 44])
  polygon(c, '#729fc3', tip, [-6, 37], [12, 54], [16, 73], [-3, 49], [-33, 68], [-10, 31])
  polygon(c, '#c9e0ef', [-64, 50], [-31, 21], [-21, 19], tip, [13, 12], [21, 14],
    [37, 31], [17, 21], [20, 28], [9, 21], [-5, 43], [-7, 26], [-18, 37],
    [-12, 22], [-36, 45], [-28, 30])
  polygon(c, '#f7fcff', tip, [13, 12], [21, 14], [39, 33], [19, 22], [30, 40],
    [8, 20], [6, 26], [2, 16], [-3, 26], [-7, 25])
  polygon(c, '#e9f7ff', [16, 34], [33, 49], [36, 45], [66, 72], [38, 57], [41, 66])
  c.restore()
}

// Cache two repeating landscape strips. Rebuilding hundreds of pines on each
// animation frame costs much more than sliding the strips at different speeds.
const landscapes = new WeakMap()
function landscape(c, canvas, w, h, travel) {
  const period = 2.4 * h
  let cache = landscapes.get(canvas)
  if (!cache || cache.width !== canvas.width || cache.height !== canvas.height) {
    const makeStrip = draw => {
      const layer = document.createElement('canvas')
      layer.height = canvas.height
      layer.width = Math.round(layer.height * 2.4)
      const ctx = layer.getContext('2d')
      ctx.scale(layer.width / 960, layer.height / 400)
      draw(ctx)
      return layer
    }
    const mountains = makeStrip(ctx => {
      rect(ctx, '#bbd7e9', 0, 230, 960, 170)
      for (const offset of [-960, 0, 960]) {
        for (const [x, y] of [[35, 185], [350, 166], [510, 202], [824, 142], [208, 100], [685, 155]]) {
          peak(ctx, offset + x, y, 302 - y)
        }
      }
      rect(ctx, wash(ctx, 84, 283, '#effaff00', '#d9f1ff77', '#eaf9fd'), 0, 0, 960, 400)
    })
    const forest = makeStrip(ctx => {
      for (const [level, color] of ['#97c7d1','#66a6b2','#377d8b', '#215969'].entries()) {
        const count = 225 - level * 42
        for (let i = -6; i < count + 6; i++) {
          const k = (i + count) % count
          const x = (i + noise(k) * .55) * 960 / count
          const phase = tau * x / 960
          const y = 251 + 25 * level + 19 * Math.sin(2 * phase - level)
            + 8 * Math.cos(5 * phase + level)
          const size = (11 + level * 12) * (.37 + .94 * noise(k * 7 + level))
          rect(ctx, color, x - 10, y - 1, 21, 400 - y)
          rect(ctx, color, x - .6, y - size, 1.2, size)
          for (let j = 0; j < 5; j++) {
            const r = size * (.07 + .022 * j), top = y - size * (1 - j * .165)
            polygon(ctx, color, [x, top], [x - r, top + size * .36],
              [x, top + size * .30], [x + r, top + size * .36])
          }
        }
        rect(ctx, wash(ctx, 221 + level * 29, 278 + level * 30, '#dcf7ff00','#dcf7ffb0'), 0, 0, 960, 400)
      }
    })
    cache = { mountains, forest, width:canvas.width, height:canvas.height }
    landscapes.set(canvas, cache)
  }
  const tile = (layer, dx) => {
    for (let x = -((dx % period + period) % period); x < w; x += period) {
      c.drawImage(layer, x, 0, period + .4, h)
    }
  }
  sky(c, w, h)
  tile(cache.mountains, travel * .045)
  tile(cache.forest, travel * .28)
}

function ground(c, w, h, x, y, scale, grade) {
  c.save()
  c.translate(x, y)
  c.transform(scale, -grade * scale, 0, 1, 0, 0)
  const lo = Math.floor(-x / scale) - 1, hi = Math.ceil((w - x) / scale) + 1
  rect(c, wash(c, 0, 70, '#274659', '#142b3f'), lo, 0, hi-lo, h)
  rect(c, '#346c5b', lo, 0, hi-lo, 10)
  rect(c, '#74b97b', lo, 0, hi-lo, 6)
  rect(c, '#c2e883', lo, -1, hi-lo, 3)
  c.restore()
  for (let n = lo; n <= hi; n++) {
    for (let j = 0; j < 20; j++) {
      const k = 20*n + j, u = n + j / 20, px = x + u * scale, py = y - u * scale * grade
      if (noise(k) > .35) {
        polygon(c, noise(9*k) > .6 ? '#83bc68' : '#b0db76',
          [px - 2, py], [px - 3 + noise(7*k)*6, py - 1 - noise(k+1)*6], [px+2,py+1])
      }
      oval(c, '#99c1cd30', px, py + 12 + noise(k) * 54, 1 + noise(k+13)*2, 1)
      if (j%4 === 0) rect(c, j ? '#83a7bd99' : '#c0d5e4', px, py + 11, 1, j ? 4 : 8)
    }
    const px = x + n * scale, py = y - n * scale * grade
    c.fillStyle = '#c5deec'
    c.font = '11px ui-monospace, monospace'
    c.textAlign = 'center'
    c.fillText(n+' u', px, py + 32)
    if (n === 0) {
      const pole = Math.min(105, 1.32 * scale)
      rect(c, '#496077', px-1.5, py - pole, 3, pole)
      oval(c, '#f4f7f9', px, py - pole-1, 3)
      polygon(c, '#fa7241', [px,py-pole+1], [px-.38*pole,py-.88*pole], [px,py-.76*pole])
    }
  }
}

const ink = '#112839', orange = '#ff7926'
function joint(c, x, y, r) {
  oval(c, ink, x, y, r)
  oval(c, '#7797a9', x, y, r*.83)
  oval(c, ink, x, y, r*.64)
  oval(c, orange, x, y, r*.48)
  oval(c, '#ffb351', x, y-1.5, r*.27)
}

function robot(c, scale, angle, left, right) {
  c.scale(scale/100, scale/100)
  c.rotate(-angle)
  for (const [x, a] of [[-38,left], [38,right]]) {
    c.save()
    c.translate(x, 18)
    c.rotate(angle - a)
    rect(c, ink, -9, -4, 18, 103, 9)
    rect(c, '#648192', -5, 5, 10, 83, 4)
    rect(c, '#d5ebf7', -3, 5, 4, 74)
    rect(c, ink, -13, 5, 26, 37, 8)
    rect(c, '#a7c0d3', -10, 6, 20, 32, 5)
    rect(c, '#fff', -6, 6, 16, 29, 4)
    rect(c, orange, -10, 27, 20, 6)
    rect(c, ink, -11, 60, 22, 27, 6)
    rect(c, '#567183', -7, 65, 14, 11, 3)
    rect(c, '#cbe4f3', -3, 65, 9, 10, 2)
    rect(c, ink, -12, 84, 27, 20, 9)
    rect(c, orange, -9, 86, 20, 9, 4)
    c.restore()
  }
  rect(c, ink, -34, -47, 4, 21, 2)
  oval(c, ink, -32, -48, 6)
  oval(c, orange, -32, -48, 4)
  rect(c, ink, -58, -30, 116, 62, 19)
  rect(c, wash(c,-27,26,'#ffffff','#f9fcff','#97b4c9'), -54, -26, 108, 52, 15)
  rect(c, orange, -54, -24, 22, 46, 13)
  rect(c, '#ffb645', -49, -23, 15, 6, 3)
  for (let i=0;i<3;i++) rect(c, '#903818', -50, -10 + i*6, 11, 3, 2)
  rect(c, '#7899b1', -20, -20, 71, 39, 16)
  rect(c, wash(c,-19,16,'#2c536f','#071b28'), -19, -19, 69, 35, 15)
  rect(c, '#ffffff40', -10, -16, 45, 3, 1.5)
  c.shadowColor = '#00faff'
  c.shadowBlur = 7
  for (const x of [4, 28]) rect(c, '#78ffff', x, -10, 7, 17, 4)
  c.shadowBlur = 0
  joint(c, -38, 18, 15)
  joint(c, 38, 18, 15)
}

export function drawScene(canvas, replay, seconds) {
  const w = canvas.clientWidth, h = canvas.clientHeight
  if (!w || !h || !replay?.frames?.length) return
  const ratio = Math.min(3, window.devicePixelRatio || 1)
  if (canvas.width !== Math.round(w * ratio)) canvas.width = Math.round(w * ratio)
  if (canvas.height !== Math.round(h * ratio)) canvas.height = Math.round(h * ratio)
  const c = canvas.getContext('2d')
  c.setTransform(ratio, 0, 0, ratio, 0, 0)
  const [x,y,angle,left,right] = samplePose(replay, seconds)
  const scale = Math.min(h*.208, w*.231), grade = replay.grade || 0
  const cx = w * .46
  // Leave room for the distance ruler at the low end of an uphill course.
  const floor = h - Math.max(50, h*.158, 39 + cx * grade)
  landscape(c, canvas, w, h, x * scale)
  ground(c, w, h, cx-x*scale, floor+x*grade*scale, scale, grade)
  c.save()
  c.translate(cx, floor)
  c.save()
  c.rotate(-Math.atan(grade))
  oval(c, '#0d253860', 0, 1, scale*.77, scale*.058)
  c.restore()
  c.translate(0, -(y-x*grade)*scale)
  robot(c, scale, angle, left, right)
  c.restore()
}
