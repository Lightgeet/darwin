import React, { useState } from "react";
import { ArrowUpRight } from "lucide-react";
import study from "../../experiments/study.json";
import { methods } from "./Lab.jsx";
import Traction from "./Traction.jsx";

export default function Experiments({ repo }) {
  const [traction, choose] = useState(location.hash === "#friction");
  return (
    <article className={traction ? "traction" : ""}>
      <div className="line study-tabs">
        <h1>Experiments</h1>
        <div className="toggle">
          <button aria-pressed={!traction} onClick={() => choose(false)}>
            Search & timing
          </button>
          <button aria-pressed={traction} onClick={() => choose(true)}>
            Gait & friction
          </button>
        </div>
      </div>
      {traction ? <Traction repo={repo} /> : <Timing repo={repo} />}
    </article>
  );
}

function Timing({ repo }) {
  const [slope, set] = useState(false);
  const [clock, timing] = useState(true);
  const metric = slope ? "slope_distance" : "distance";
  const groups = study.summary.filter((g) => g.clock === clock);
  const comparison = study.contrasts.find(
    (x) =>
      x.a[0] === "crossover" &&
      x.b[0] === "random" &&
      x.a[1] === clock &&
      x.b[1] === clock &&
      x.metric === metric,
  );
  const limit = Math.max(
    ...study.runs.flatMap((r) => [r.distance, r.slope_distance]).map(Math.abs),
  );
  return (
    <>
      <p>
        We trained 30 populations on flat ground, with 800 evaluations each. For
        each seed we selected the highest-fitness controller from the entire
        run, then tested it on a 6% uphill grade.
      </p>
      <section className="panel article">
        <div className="line experiment-controls">
          <div className="toggle">
            {["Flat ground", "6% incline"].map((l, i) => (
              <button
                key={l}
                aria-pressed={slope === !!i}
                onClick={() => set(!!i)}
              >
                {l}
              </button>
            ))}
          </div>
          <div className="toggle">
            {["Clock on", "Clock off"].map((l, i) => (
              <button
                key={l}
                aria-pressed={clock === !i}
                onClick={() => timing(!i)}
              >
                {l}
              </button>
            ))}
          </div>
        </div>
        <h2>Median distance</h2>
        {groups.map((g) => (
          <div className="comparison" key={g.method}>
            <div className="line">
              {methods[g.method]}
              <strong>{g[metric].median.toFixed(2)} u</strong>
            </div>
            <div>
              <div style={{ width: (g[metric].median / limit) * 100 + "%" }} />
            </div>
            <small>
              Mean {g[metric].mean.toFixed(2)} u · Sample variance{" "}
              {g[metric].variance.toFixed(2)} u² ·{" "}
              {slope ? g.slope_falls : g.falls} falls in {g[metric].n} trials
            </small>
          </div>
        ))}
        <p>
          With the clock {clock ? "on" : "off"}, crossover plus mutation went
          farther than random search in {comparison.wins} of {comparison.n}{" "}
          matched pairs {slope ? "uphill" : "on flat ground"}. The mean paired
          difference was {comparison.mean > 0 ? "+" : ""}
          {comparison.mean.toFixed(2)} units. Five seeds give us a small sample.
        </p>
        <table>
          <caption>Individual distances in simulation units</caption>
          <thead>
            <tr>
              <th>Seed</th>
              <th>Random</th>
              <th>Mutation</th>
              <th>
                Crossover +<br />
                mutation
              </th>
            </tr>
          </thead>
          <tbody>
            {study.seeds.map((seed) => (
              <tr key={seed}>
                <td>{seed}</td>
                {groups.map((g) => {
                  const run = study.runs.find(
                    (r) =>
                      r.seed === seed &&
                      r.clock === clock &&
                      r.method === g.method,
                  );
                  return (
                    <td key={g.method}>
                      {run[metric].toFixed(2)}
                      {run[slope ? "slope_fell" : "fell"] ? " *" : ""}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
        <small>
          * Trial ended in a fall. Negative distance means the robot finished
          behind the start.
        </small>
        <a
          href={repo + "/blob/main/docs/experiments.md"}
          target="_blank"
          rel="noreferrer"
        >
          Read the full experiment <ArrowUpRight />
        </a>
      </section>
    </>
  );
}
