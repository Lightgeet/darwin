import React, { useState } from 'react'
import { BrainCircuit } from 'lucide-react'
import { decisionAt, links, nodes } from './neuralTrace.js'
import './network.css'

const signed = value => (value > 0 ? '+' : '') + value.toFixed(3)
const ink = value => value < 0 ? '#0da38c' : value > 0 ? '#255cf1' : '#71829c'
const linkLabel = edge => nodes[edge.from].name + ' → ' + nodes[edge.to].name

function Diagram({ selected, select, active, values, genome }) {
  return <div className="neural-plot">
    <div className="neural-columns"><span>Inputs</span><span>Hidden</span><span>Motors</span></div>
    <div className="neural-field">
      <svg aria-hidden="true">
        {links.map(edge => {
          const near = selected === edge.from || selected === edge.to
          const signal = values[edge.from] * genome[edge.weight]
          const strength = Math.min(1, Math.abs(signal))
          const a = nodes[edge.from], b = nodes[edge.to]
          return <line key={edge.weight}
            x1={a.x+'%'} y1={a.y+'%'} x2={b.x+'%'} y2={b.y+'%'}
            stroke={near ? ink(signal) : '#a3b2c8'}
            strokeOpacity={active === edge ? 1 : near ? .28 + .6 * strength : .19}
            strokeWidth={active === edge ? 3 : near ? 1 + strength : 1}/>
        })}
      </svg>
      {nodes.map(({name, x, y, layer}, i) =>
        <button key={name} className={'neural-dot layer-' + layer}
          style={{left:x+'%', top:y+'%', '--tone':ink(values[i])}}
          aria-label={name} aria-pressed={selected === i}
          title={name + '  ' + signed(values[i])}
          onClick={() => select(i)}>
          <i style={{opacity:.1 + Math.abs(values[i])*.9}}/>
          {layer !== 1 && <span>{name}</span>}
        </button>
      )}
    </div>
  </div>
}

export default function Network({ row, seconds }) {
  const [selected, focus] = useState(20)
  const [weight, setWeight] = useState(null)
  const decision = decisionAt(row.replay, seconds)
  if (!decision || !Array.isArray(row.genome) || row.genome.length !== 134 || !row.genome.every(Number.isFinite)) {
    return <section className="panel neural"><h2><BrainCircuit/>Neural controller</h2>
      <p>This replay has no recorded activations. Start a new run to inspect the controller.</p>
    </section>
  }
  const { values, tick } = decision
  const node = nodes[selected]
  const choices = links.filter(edge => edge.from === selected || edge.to === selected)
  const active = choices.find(edge => edge.weight === weight) || choices[0]
  const w = row.genome[active.weight]
  return <section className="panel neural">
    <div className="line neural-head">
      <h2><BrainCircuit/>Neural controller</h2>
      <small>Gen {row.generation} · Decision {tick+1} / {row.replay.activations.length}</small>
    </div>
    <div className="neural-layout">
      <Diagram selected={selected} select={i => { focus(i); setWeight(null) }}
        active={active} values={values} genome={row.genome}/>
      <div className="neural-info">
        <div className="line"><h3>{node.name}</h3><strong>{signed(values[selected])}</strong></div>
        <div className="neural-scale"><i style={{
          left:50 + Math.min(0, values[selected]) * 50 + '%',
          width:Math.abs(values[selected]) * 50 + '%',
          background:ink(values[selected]),
        }}/></div>
        <label>Connection
          <select value={active.weight} onChange={e => setWeight(Number(e.target.value))}>
            {choices.map(edge => <option key={edge.weight} value={edge.weight}>{linkLabel(edge)}</option>)}
          </select>
        </label>
        <dl>
          <div className="line"><dt>Source value</dt><dd>{signed(values[active.from])}</dd></div>
          <div className="line"><dt>Weight</dt><dd>{signed(w)}</dd></div>
          <div className="line"><dt>Contribution</dt><dd>{signed(w * values[active.from])}</dd></div>
          <div className="line"><dt>Target bias</dt><dd>{signed(row.genome[nodes[active.to].bias])}</dd></div>
        </dl>
      </div>
    </div>
    <div className="neural-help">
      <span><i/>Positive <i/>Negative</span>
      <p>Select a node to inspect its connections. Each line contributes the source value × weight. The target applies tanh to their sum plus its bias.</p>
    </div>
  </section>
}
