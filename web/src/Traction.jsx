import React, { useEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  Check,
  Minus,
  Pause,
  Play,
  RotateCcw,
} from "lucide-react";
import { drawScene, samplePose } from "./scene.js";
import data from "../../experiments/friction.json";
import "./traction.css";

const labels = ["Original", "Slip penalty"];
const surfaceNames = ["Low", "Training", "High"];
const fmt = (n, d = 2) =>
  n == null ? "—" : n.toFixed(d).replace(/^-0\.0+$/, (v) => v.slice(1));
function widespreadStalls(mu) {
  return data.summary
    .filter((g) => g.friction === mu)
    .every((g) => g.stalls > data.seeds.length / 2);
}

function PairedViewer({ seed, mu, records }) {
  const [frames, load] = useState(null),
    [error, fail] = useState("");
  const [time, seek] = useState(0),
    [playing, play] = useState(
      !matchMedia("(prefers-reduced-motion: reduce)").matches,
    );
  const slots = useRef([]),
    cursor = useRef(0);
  const duration = Math.max(...records.map((r) => r.seconds));
  function jump(n) {
    cursor.current = n;
    seek(n);
  }
  useEffect(() => {
    const signal = new AbortController();
    fetch("/api/traction/" + seed + "?friction=" + mu, {
      signal: signal.signal,
    })
      .then(async (res) => {
        if (res.ok) return res.json();
        if (res.status === 409) throw Error((await res.json()).detail);
        throw Error("Start the latest local server to replay these champions.");
      })
      .then(load)
      .catch((e) => {
        if (!signal.signal.aborted) fail(e.message);
      });
    return () => signal.abort();
  }, [seed, mu]);
  useEffect(() => {
    if (!frames) return;
    const draw = () =>
      frames.forEach((r, i) => drawScene(slots.current[i], r, cursor.current));
    let raf,
      last = performance.now();
    function update(now) {
      if (playing) {
        const t = cursor.current + Math.min(0.1, (now - last) / 1000);
        jump(t > duration + 0.7 ? 0 : t);
      }
      last = now;
      draw();
      if (playing) raf = requestAnimationFrame(update);
    }
    const resize = new ResizeObserver(draw);
    slots.current.forEach((c) => resize.observe(c));
    raf = requestAnimationFrame(update);
    return () => {
      resize.disconnect();
      cancelAnimationFrame(raf);
    };
  }, [frames, playing, duration]);
  if (!frames)
    return (
      <p className="pair-load">{error || "Replaying both saved genomes…"}</p>
    );
  const t = Math.min(time, duration);
  function scrub(n) {
    jump(n);
    frames.forEach((r, i) => drawScene(slots.current[i], r, n));
  }
  return (
    <>
      <div className="pair-grid">
        {frames.map((r, i) => (
          <div className="trial" key={i}>
            <canvas
              aria-label={labels[i] + " trajectory"}
              ref={(el) => {
                slots.current[i] = el;
              }}
            />
            <div className="hud">
              <span className="tag">{labels[i]}</span>
              <span className="tag">
                {t >= r.seconds && r.fell ? "Fell · " : ""}
                {fmt(samplePose(r, t)[0])} u
              </span>
            </div>
          </div>
        ))}
      </div>
      <div className="transport">
        <button
          className="round primary"
          title={playing ? "Pause pair" : "Play pair"}
          onClick={() => play(!playing)}
        >
          {playing ? (
            <Pause fill="currentColor" />
          ) : (
            <Play fill="currentColor" />
          )}
        </button>
        <button title="Restart pair" onClick={() => scrub(0)}>
          <RotateCcw />
        </button>
        <input
          type="range"
          min="0"
          max={duration}
          step=".01"
          value={t}
          style={{ "--fill": (100 * t) / duration + "%" }}
          aria-label="Pair time"
          onChange={(e) => scrub(+e.target.value)}
        />
        <time>
          {fmt(t, 1)} / {fmt(duration, 1)} s
        </time>
      </div>
    </>
  );
}

function Summary({ mu }) {
  const groups = data.weights.map((w) =>
    data.summary.find((s) => s.friction === mu && s.slip_weight === w),
  );
  const c = data.comparisons.find((c) => c.friction === mu);
  const metrics = [
    [
      "Contact slip",
      "slip",
      (g) => fmt(g.slip_speed.median, 3) + " u/s",
      "Reduce ≥10%",
    ],
    ["Distance", "progress", (g) => fmt(g.distance.median) + " u", "Keep ≥90%"],
    [
      "Second half",
      "late",
      (g) => fmt(g.late_distance.median) + " u",
      "Keep ≥90%",
    ],
    ["Falls", "falls", (g) => g.falls, "No increase"],
    ["Stalls", "stalls", (g) => g.stalls, "No increase"],
    [
      "Airborne",
      "airtime",
      (g) => fmt(100 * g.airborne_fraction.median, 1) + "%",
      "At most +5 pp",
    ],
  ];
  const d = c.paired.slip_speed;
  const stalled = widespreadStalls(mu);
  const reduction =
    100 * (1 - groups[1].slip_speed.median / groups[0].slip_speed.median);
  return (
    <section className="panel article group-results">
      <div className="line">
        <h2>Across {data.seeds.length} matched seeds</h2>
        <span className={"result " + (c.passed && !stalled ? "met" : "")}>
          {stalled
            ? "Most robots stalled"
            : c.passed
              ? "All targets met"
              : "Targets missed"}
        </span>
      </div>
      <p>
        {stalled ? (
          <>
            The original robots barely moved. With the penalty,{" "}
            {groups[1].stalls} of {data.seeds.length} robots still stalled. Low
            slip here is weak evidence for a better gait, even when the relative
            targets are met.
          </>
        ) : (
          <>
            Median slip {reduction >= 0 ? "fell" : "rose"}{" "}
            {fmt(Math.abs(reduction), 1)}%. In {c.joint_wins.length} of{" "}
            {data.seeds.length} pairs, the penalty robot slipped less and kept
            at least 90% of both distances without falling, stalling or
            exceeding the airtime limit.
          </>
        )}
      </p>
      <table>
        <thead>
          <tr>
            <th>Measure</th>
            <th>Original</th>
            <th>Penalty</th>
            <th>Target</th>
          </tr>
        </thead>
        <tbody>
          {metrics.map(([label, key, read, target]) => (
            <tr key={key}>
              <td>{label}</td>
              {groups.map((g, i) => (
                <td key={i}>{read(g)}</td>
              ))}
              <td>
                <span
                  className={c.checks[key] ? "pass" : "miss"}
                  aria-label={c.checks[key] ? "Met" : "Missed"}
                >
                  {target}
                  {c.checks[key] ? <Check /> : <Minus />}
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <small>
        Group medians except counts. A stall means less than 1 unit of progress
        in the second half. One percentage point is 1 pp.
      </small>
      {d.ci95 && (
        <p>
          Mean paired change in slip was {d.mean > 0 ? "+" : ""}
          {fmt(d.mean, 3)} u/s. The 95% bootstrap interval runs from{" "}
          {fmt(d.ci95[0], 3)} to {fmt(d.ci95[1], 3)} u/s. Negative values favor
          the penalty.
        </p>
      )}
    </section>
  );
}

export default function Traction({ repo }) {
  const [mu, change] = useState(1.15),
    [seed, pick] = useState(data.seeds[0]);
  const records = data.weights.map((w) =>
    data.runs
      .find((r) => r.seed === seed && r.slip_weight === w)
      .surfaces.find((s) => s.friction === mu),
  );
  return (
    <>
      <p>
        We trained one population with the original score and one with a slip
        weight of 0.5. Switch the floor friction to see how both champions move
        without retraining.
      </p>
      <section className="panel traction-stage">
        <div className="line pair-options">
          <div className="toggle">
            {data.frictions.map((v, i) => (
              <button key={v} aria-pressed={v === mu} onClick={() => change(v)}>
                {surfaceNames[i]} · {v}
              </button>
            ))}
          </div>
          <select
            value={seed}
            aria-label="Study seed"
            onChange={(e) => pick(+e.target.value)}
          >
            {data.seeds.map((s) => (
              <option value={s} key={s}>
                Seed {s}
              </option>
            ))}
          </select>
        </div>
        {widespreadStalls(mu) && (
          <div className="caution">
            Most robots stalled on this surface. Check second-half distance
            alongside slip.
          </div>
        )}
        <PairedViewer
          key={mu + "-" + seed}
          mu={mu}
          seed={seed}
          records={records}
        />
        <div className="pair-readings">
          {records.map((s, i) => (
            <div key={i}>
              <h3>
                {labels[i]} ·{" "}
                {s.fell
                  ? "Fell at " + fmt(s.seconds) + " s"
                  : s.motion.late_distance < 1
                    ? "Stalled"
                    : "Finished"}
              </h3>
              <dl>
                {[
                  ["Slip", fmt(s.motion.slip_speed, 3) + " u/s"],
                  ["Distance", fmt(s.distance) + " u"],
                  ["Second half", fmt(s.motion.late_distance) + " u"],
                ].map(([k, v]) => (
                  <div key={k}>
                    <dt>{k}</dt>
                    <dd>{v}</dd>
                  </div>
                ))}
              </dl>
            </div>
          ))}
        </div>
      </section>
      <Summary mu={mu} />
      <p>
        Each controller had up to 15 seconds per trial. Each search scored 800
        candidates on the training surface. The contact measurement includes
        light touches, so slip speed alone cannot establish a natural gait.
      </p>
      <a
        href={repo + "/blob/main/docs/friction.md"}
        target="_blank"
        rel="noreferrer"
      >
        Methods and results <ArrowUpRight />
      </a>
    </>
  );
}
