import React, { useRef, useEffect, useState } from "react";
import {
  Play,
  Pause,
  RotateCcw,
  Maximize,
  Minimize,
  ChevronLeft,
  ChevronRight,
  Columns2,
  Mountain,
  ChartNoAxesCombined,
  SlidersHorizontal,
  ChevronDown,
  Footprints,
  Trophy,
} from "lucide-react";
import Network from "./Network.jsx";
import { drawScene } from "./scene.js";

export const methods = {
  mutation: "Mutation only",
  crossover: "Crossover + mutation",
  random: "Random search",
};
export const terrain = { flat: "Flat ground", slope: "6% incline" };
const pretty = (t) =>
  Math.floor(t / 60) + ":" + String(Math.floor(t % 60)).padStart(2, "0");
const num = (x) => x.toFixed(2);
function Replay({ row, first, auto, onTime }) {
  const baseline = useRef();
  const [compare, toggle] = useState(false);
  const split = compare && row !== first;
  const duration = split
    ? Math.max(first.replay.seconds, row.replay.seconds)
    : row.replay.seconds;
  const canvas = useRef(),
    stage = useRef(),
    time = useRef(0);
  const [t, seek] = useState(0),
    [playing, play] = useState(auto),
    [speed, rate] = useState(1),
    [big, expand] = useState(false);
  const r = row.replay;
  const jump = (n) => {
    time.current = n;
    seek(n);
    onTime(Math.floor(n * r.fps) / r.fps);
  };
  useEffect(() => {
    const resize = () => expand(!!document.fullscreenElement);
    document.addEventListener("fullscreenchange", resize);
    return () => document.removeEventListener("fullscreenchange", resize);
  }, []);
  useEffect(() => {
    jump(0);
    if (auto) play(true);
  }, [row, auto, split]);
  useEffect(() => {
    let raf,
      last = performance.now();
    const draw = () => {
      if (split) drawScene(baseline.current, first.replay, time.current);
      drawScene(canvas.current, r, time.current);
    };
    const frame = (now) => {
      if (playing) {
        let nt = time.current + Math.min((now - last) / 1000, 0.1) * speed;
        if (nt > duration + 0.45) nt = 0;
        jump(nt);
      }
      last = now;
      draw();
      if (playing) raf = requestAnimationFrame(frame);
    };
    const size = new ResizeObserver(draw);
    size.observe(canvas.current);
    raf = requestAnimationFrame(frame);
    return () => {
      cancelAnimationFrame(raf);
      size.disconnect();
    };
  }, [r, playing, speed, split, first]);
  function scrub(n) {
    jump(n);
    drawScene(canvas.current, r, n);
    if (split) drawScene(baseline.current, first.replay, n);
  }
  const end = Math.min(t, duration);
  return (
    <section className="panel viewer" ref={stage}>
      <div className={"scenes " + (split ? "split" : "")}>
        {split && (
          <div className="world">
            <canvas ref={baseline} aria-label="Generation 1 comparison" />
            <div className="hud">
              <span className="tag">
                Gen 1 · {num(first.replay.distance)} u{" "}
                {end >= first.replay.seconds && first.replay.fell
                  ? "· Fell"
                  : ""}
              </span>
            </div>
          </div>
        )}
        <div className="world">
          <canvas
            ref={canvas}
            aria-label={"Robot simulation for generation " + row.generation}
          />
          <div className="hud">
            <span className="tag">
              {split ? (
                <span>
                  Gen {row.generation} · {num(r.distance)} u
                </span>
              ) : (
                <>
                  <Trophy size={15} />
                  Champion <i /> Gen {row.generation}
                </>
              )}
              {end >= r.seconds && r.fell ? " · Fell" : ""}
            </span>
            {!split && (
              <span className="tag place">
                <Mountain size={16} />
                {terrain[r.terrain]}
              </span>
            )}
          </div>
        </div>
      </div>
      <div className="transport">
        <button
          className="round primary"
          title={playing ? "Pause" : "Play"}
          onClick={() => play(!playing)}
        >
          {playing ? (
            <Pause fill="currentColor" />
          ) : (
            <Play fill="currentColor" />
          )}
        </button>
        <button title="Restart replay" onClick={() => scrub(0)}>
          <RotateCcw />
        </button>
        <time>
          {pretty(end)} <em>/ {pretty(duration)}</em>
        </time>
        <input
          aria-label="Replay time"
          type="range"
          min="0"
          step=".01"
          max={duration}
          value={end}
          style={{ "--fill": (100 * end) / duration + "%" }}
          onChange={(e) => scrub(+e.target.value)}
        />
        <label className="speed">
          {speed}×<ChevronDown size={14} />
          <select
            aria-label="Playback speed"
            value={speed}
            onChange={(e) => rate(+e.target.value)}
          >
            {[0.25, 0.5, 1, 1.5, 2, 4].map((n) => (
              <option key={n} value={n}>
                {n}×
              </option>
            ))}
          </select>
        </label>
        <button
          className="compare"
          title={split ? "Exit comparison" : "Compare with generation 1"}
          aria-pressed={split}
          disabled={row === first}
          onClick={() => toggle(!split)}
        >
          <Columns2 />
        </button>
        {document.fullscreenEnabled && (
          <button
            title={big ? "Exit full screen" : "Full screen"}
            onClick={() =>
              big
                ? document.exitFullscreen()
                : stage.current.requestFullscreen()
            }
          >
            {big ? <Minimize /> : <Maximize />}
          </button>
        )}
      </div>
    </section>
  );
}

function Fitness({ rows, index, choose }) {
  const [mode, change] = useState(false);
  const available = rows.every((r) => Number.isFinite(r.diversity));
  const diversity = available && mode;
  if (diversity) rows = rows.map((r) => ({ ...r, best: r.diversity, mean: 0 }));
  const [hover, set] = useState(null);
  const low = Math.min(0, ...rows.map((r) => r.mean)),
    high = Math.max(diversity ? 0.05 : 1, ...rows.map((r) => r.best));
  const step =
    [0.05, 0.1, 0.2, 0.25, 0.5, 1, 2, 4, 5, 10, 20, 30, 50, 100].find(
      (s) => (high - low) / s <= 4.5,
    ) ?? 100;
  const bottom = Math.floor(low / step) * step,
    top = Math.ceil(high / step) * step;
  const x = (i) => 34 + (i / Math.max(1, rows.length - 1)) * 310,
    y = (v) => 12 + ((top - v) / (top - bottom)) * 138;
  const line = (k) =>
    rows.map((r, i) => (i ? "L" : "M") + x(i) + " " + y(r[k])).join(" ");
  const ticks = Array.from(
    { length: Math.round((top - bottom) / step) + 1 },
    (_, i) => bottom + i * step,
  );
  const selected = hover !== null && rows[hover] ? hover : index;
  function nearest(e) {
    let b = e.currentTarget.getBoundingClientRect();
    return Math.max(
      0,
      Math.min(
        rows.length - 1,
        Math.round(
          ((((e.clientX - b.left) / b.width) * 360 - 34) / 310) *
            (rows.length - 1),
        ),
      ),
    );
  }
  return (
    <div className="chart">
      <div className="line">
        <select
          aria-label="Chart metric"
          className="metric"
          value={diversity ? "diversity" : "fitness"}
          onChange={(e) => change(e.target.value === "diversity")}
        >
          <option value="fitness">Fitness</option>
          <option value="diversity" disabled={!available}>
            Diversity
          </option>
        </select>
        {diversity ? (
          <small>RMS spread · {rows[index].best.toFixed(3)}</small>
        ) : (
          <div className="legend">
            <span />
            Best
            <span />
            Mean
          </div>
        )}
      </div>
      <svg
        viewBox="0 0 360 182"
        role="img"
        aria-label={
          diversity ? "Genome diversity by generation" : "Fitness by generation"
        }
        onPointerMove={(e) => set(nearest(e))}
        onPointerLeave={() => set(null)}
        onClick={(e) => choose(nearest(e))}
      >
        <defs>
          <linearGradient id="shade" x2="0" y2="1">
            <stop stopColor="#2961fa" stopOpacity=".15" />
            <stop offset="1" stopColor="#2961fa" stopOpacity=".005" />
          </linearGradient>
        </defs>
        {ticks.map((v) => (
          <g key={v}>
            <text x="22" y={y(v) + 4} textAnchor="end">
              {+v.toFixed(2)}
            </text>
            <path
              d={`M34 ${y(v)}h310`}
              stroke="#dde4ef"
              strokeDasharray="3 4"
            />
          </g>
        ))}
        {rows.map((r, i) =>
          i === 0 ||
          i === rows.length - 1 ||
          ((i + 1) % Math.max(2, Math.ceil(rows.length / 4)) === 0 &&
            rows.length - 1 - i >= Math.ceil(rows.length / 10)) ? (
            <text key={i} x={x(i)} y={174} textAnchor="middle">
              {i + 1}
            </text>
          ) : null,
        )}
        <path
          d={line("best") + "L" + x(rows.length - 1) + " 150 H34 Z"}
          fill="url(#shade)"
        />
        <path
          d={`M${x(selected)} 12v138`}
          stroke="#8596b3"
          strokeDasharray="3 3"
        />
        {(diversity ? ["best"] : ["mean", "best"]).map((k, i) => (
          <g
            key={k}
            stroke={k === "best" ? "#255cf1" : "#0da38c"}
            fill="none"
            strokeWidth="2.6"
            strokeLinejoin="round"
          >
            <path d={line(k)} />
            <circle
              cx={x(selected)}
              cy={y(rows[selected][k])}
              r="4.4"
              fill={k === "best" ? "#255cf1" : "#0da38c"}
              stroke="white"
              strokeWidth="1.5"
            />
          </g>
        ))}
      </svg>
      {hover !== null && (
        <div
          className="tooltip"
          style={{ left: selected >= rows.length / 2 ? "15%" : "55%" }}
        >
          Gen {selected + 1}
          <br />
          {diversity ? (
            "RMS " + rows[selected].best.toFixed(3)
          ) : (
            <>
              Best {num(rows[selected].best)}
              <br />
              Mean {num(rows[selected].mean)}
            </>
          )}
        </div>
      )}
    </div>
  );
}

export default function Lab({ run, index, choose, live }) {
  const { rows, config: c } = run;
  const [seconds, setSeconds] = useState(0);
  const row = rows[index],
    r = row.replay;
  const max = Math.max(...rows.map((q) => q.best)),
    min = Math.min(...rows.map((q) => q.best), 0);
  return (
    <>
      <div className="layout">
        <div className="stack">
          <Replay
            first={rows[0]}
            row={row}
            onTime={setSeconds}
            auto={!matchMedia("(prefers-reduced-motion: reduce)").matches}
          />
          <section className="panel timeline">
            <div className="line">
              <h2>
                Generation <b>{row.generation}</b> <em>/ {c.generations}</em>
              </h2>
              <div className="arrows">
                {live && index !== rows.length - 1 && (
                  <button onClick={() => choose(rows.length - 1)}>
                    Latest
                  </button>
                )}
                <button
                  title="Previous generation"
                  disabled={!index}
                  onClick={() => choose(index - 1)}
                >
                  <ChevronLeft />
                </button>
                <button
                  title="Next generation"
                  disabled={index === rows.length - 1}
                  onClick={() => choose(index + 1)}
                >
                  <ChevronRight />
                </button>
              </div>
            </div>
            <div className="bars">
              {Array.from({ length: c.generations }, (_, i) => (
                <button
                  key={i}
                  title={
                    rows[i]
                      ? `Gen ${i + 1} · fitness ${num(rows[i].best)}`
                      : "Pending"
                  }
                  aria-label={"Generation " + (i + 1)}
                  aria-pressed={i === index}
                  disabled={!rows[i]}
                  onClick={() => choose(i)}
                >
                  <span
                    style={{
                      height: rows[i]
                        ? 10 +
                          (90 * (rows[i].best - min)) / (max - min || 1) +
                          "%"
                        : "100%",
                    }}
                  />
                </button>
              ))}
            </div>
            <div className="line ends">
              <span>Gen 1</span>
              <span>Gen {c.generations}</span>
            </div>
          </section>
        </div>
        <aside className="stack">
          <section className="panel metrics">
            <h2>
              <ChartNoAxesCombined />
              Performance
            </h2>
            <div className="numbers">
              <div>
                <small>Best fitness</small>
                <strong>{num(row.best)}</strong>
              </div>
              <div>
                <small>Distance</small>
                <strong>
                  {num(r.distance)} <em>u</em>
                </strong>
              </div>
            </div>
            {(c.slip_weight ?? 0) > 0 && (
              <div className="line" style={{ marginBottom: 16 }}>
                <small>Base fitness {num(r.base_score)}</small>
                <small>Slip cost {num(r.slip_cost)}</small>
              </div>
            )}
            <Fitness rows={rows} index={index} choose={choose} />
          </section>
          <section className="panel settings">
            <h2>
              <SlidersHorizontal />
              Run settings
            </h2>
            <dl>
              {Object.entries({
                Method: methods[c.method],
                Population: c.population + " robots",
                "Mutation rate":
                  c.method === "random"
                    ? "Off"
                    : +(100 * c.mutation).toFixed(2) + "%",
                ...(c.method === "crossover"
                  ? {
                      "Crossover rate":
                        +((c.crossover_rate ?? 1) * 100).toFixed(2) + "%",
                    }
                  : {}),
                Clock: c.clock === false ? "Off" : "On",
                "Floor friction": c.friction ?? 1.15,
                "Slip weight": c.slip_weight ?? 0,
                "Trial duration": c.seconds + " seconds",
                "Random seed": c.seed,
              }).map(([k, v]) => (
                <div className="line" key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
          </section>
        </aside>
      </div>
      {r.motion && (
        <section className="panel motion">
          <div className="line">
            <h2>
              <Footprints />
              Motion analysis
            </h2>
            <small>
              Gen {row.generation} · {r.fell ? "Fell after" : "Completed"}{" "}
              {r.seconds.toFixed(2)} s
            </small>
          </div>
          <dl>
            {Object.entries({
              "Support switches": r.motion.support_switches,
              "Time airborne":
                (r.motion.airborne_fraction * 100).toFixed(1) + "%",
              "Both legs grounded":
                (r.motion.both_contact_fraction * 100).toFixed(1) + "%",
              "Contact slip":
                r.motion.slip_speed == null
                  ? "No contact"
                  : num(r.motion.slip_speed) + " u/s",
              "Second-half distance": num(r.motion.late_distance) + " u",
            }).map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
      <Network row={row} seconds={seconds} />
    </>
  );
}
